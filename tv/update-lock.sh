#!/bin/sh
# Update lock: no LG firmware updates, no update prompts, until you open it.
# Deployed to /var/lib/webosbrew/update-lock.sh; run at boot by
# init.d/55-update-lock, by store-mode.sh, and by NYX's Settings (as root via
# org.webosbrew.hbchannel.service/exec). Replaces Homebrew Channel's
# "Block system updates", which misses some of it (docs/modules/update-lock.md).
#   boot     at boot: hosts block now, the rest in the background
#   apply    lock everything now (hosts, LG's update settings, cached update info)
#   open     allow updates until the next reboot (or close): LG's Software
#            Update can check and install; automatic updates stay off
#   close    lock again
#   status   print "locked" or "open"
#   store    (store-mode.sh) after the hosts file was stripped for the Store:
#            block the update servers the Store doesn't need
#   scrub    LG's update settings and cached update info only (no hosts)
#   remove   (install.sh, unticked) take the lock's own hosts lines out and
#            stop the guard; LG's settings stay as they are

# Every server LG's updater (/usr/sbin/update) talks to. Homebrew Channel's
# block has only the first four; nsu.lge.com announces platform upgrades
# (webOS 25 -> 26), which is what keeps the update prompt coming.
DOMAINS="snu.lge.com su.lge.com su-dev.lge.com su-ssl.lge.com nsu.lge.com snu-dev.lge.com"
# The LG Store shares snu/su with the updater; these two it doesn't need, so
# they stay blocked while the Store is open.
STORE_KEEP="nsu.lge.com snu-dev.lge.com"
# store-mode.sh keeps everything above this line when it opens the Store
# (Homebrew Channel writes the same line, followed by its own block).
MARK='# This file is dynamically regenerated on boot by webosbrew'
OPEN=/tmp/update-lock.open
GUARD=/var/lib/webosbrew/update-guard.py
SWU=/mnt/lg/cmn_data/swupdate
UPD=/mnt/lg/cmn_data/update

# /etc/hosts sits on the read-only system: work on a copy mounted over it
# (Homebrew Channel's block did this; without it nothing could be added).
writable_hosts() {
    if ! grep -q ' /etc/hosts ' /proc/mounts; then
        cp /etc/hosts /tmp/hosts && mount --bind /tmp/hosts /etc/hosts || return 1
    fi
    if ! grep -q "^$MARK" /etc/hosts; then
        printf '\n%s (NYX update lock)\n' "$MARK" >> /etc/hosts
    fi
}

block() { # block <domain...>
    for d in "$@"; do
        grep -q "^0\.0\.0\.0 $d\$" /etc/hosts && continue
        printf '0.0.0.0 %s\n:: %s\n' "$d" "$d" >> /etc/hosts
    done
}

# Drops every line that names an update server (ours and Homebrew Channel's).
unblock() {
    awk -v list=" $DOMAINS " '
        /^[ \t]*#/ { print; next }
        { for (i = 2; i <= NF; i++) if (index(list, " " $i " ")) next; print }
    ' /etc/hosts > /tmp/hosts.ul && cat /tmp/hosts.ul > /etc/hosts
    rm -f /tmp/hosts.ul
}

setting() { # setting <json>: LG's "support" settings
    luna-send -n 1 -w 5000 luna://com.webos.settingsservice/setSystemSettings \
        "{\"category\":\"support\",\"settings\":$1}" < /dev/null > /dev/null 2>&1
}

# LG defines these as the words "true"/"false" and "on"/"off". (Homebrew
# Channel writes a JSON false, which the TV resets to "true" at the next boot.)
scrub() {
    setting '{"softwareUpdateEnable":"false","automaticUpdate":"off"}'
    # Update info LG already downloaded (what a prompt is shown from), and the
    # flag LG itself writes when automatic updates are declined.
    rm -f "$SWU/Image_Update_Info.xml" "$SWU/Package_Update_Info.xml"
    [ -d "$UPD" ] && touch "$UPD/.disagreeAutoUpdate"
}

# update-guard.py closes LG's update screens and upgrade alerts while locked
# (one copy runs). Started first thing at boot: the alert comes ~30 s after power-on.
guard() {
    [ -f "$GUARD" ] && setsid python3 "$GUARD" > /dev/null 2>&1 < /dev/null &
}

lock() {
    rm -f "$OPEN"
    writable_hosts && block $DOMAINS
    scrub
    guard
}

case "$1" in
boot)
    rm -f "$OPEN"
    writable_hosts && block $DOMAINS
    # The settings service may not answer this early, and LG's own start-up
    # can still write the settings: set them now, and once more later.
    ( scrub; sleep 120; [ -f "$OPEN" ] || scrub ) > /dev/null 2>&1 < /dev/null &
    guard
    ;;
apply)
    lock
    echo locked
    ;;
open)
    # The Store's stripped hosts file must not be restored over this later.
    [ -f /var/lib/webosbrew/store-mode.sh ] && sh /var/lib/webosbrew/store-mode.sh off > /dev/null 2>&1
    touch "$OPEN"
    unblock
    setting '{"softwareUpdateEnable":"true"}'
    echo open
    ;;
close)
    lock
    echo locked
    ;;
status)
    if [ -f "$OPEN" ]; then echo open; else echo locked; fi
    ;;
store)
    [ -f "$OPEN" ] || block $STORE_KEEP
    ;;
scrub)
    [ -f "$OPEN" ] || scrub
    ;;
remove)
    [ -f /tmp/update-guard.pid ] && kill "$(cat /tmp/update-guard.pid)" 2>/dev/null
    rm -f /tmp/update-guard.pid "$OPEN"
    # Only our lines (0.0.0.0 / ::); Homebrew Channel's 127.0.0.1 ones stay,
    # and so does the marker line (store-mode.sh needs it).
    awk -v list=" $DOMAINS " '
        ($1 == "0.0.0.0" || $1 == "::") && NF == 2 && index(list, " " $2 " ") { next }
        { print }
    ' /etc/hosts > /tmp/hosts.ul && cat /tmp/hosts.ul > /etc/hosts
    rm -f /tmp/hosts.ul
    ;;
*)
    echo "usage: $0 boot|apply|open|close|status" >&2
    exit 2
    ;;
esac
