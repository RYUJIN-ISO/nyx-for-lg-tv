# Update lock

Keeps LG's firmware updates and update prompts away until you decide to
update. An LG update can remove root (and NYX with it), so this protects
everything else. It replaces Homebrew Channel's **Block system updates**,
which misses part of it (below); with the update lock installed, that switch
can be turned off.

| | |
|---|---|
| Installer | **Update lock** (`UPDATE_LOCK`), in every preset |
| Switch | Settings, **System Updates** in NYX: opens updates until the TV restarts, after a confirmation, and opens LG's Software Update. Pressing it again locks at once |
| On the TV | `/var/lib/webosbrew/update-lock.sh`, the guard `update-guard.py`, boot hook `init.d/55-update-lock`; log of closed update screens `/tmp/update-guard.log` |
| Removed by | unticking it in `install.sh`: its hosts lines leave at once, the guard stops, the files go. LG's update settings stay as they are (automatic updates off) |

## What it does

At every boot, and whenever it is locked again:

1. **Blocks all of LG's update servers** in `/etc/hosts`: `snu`, `su`,
   `su-dev`, `su-ssl`, `nsu` and `snu-dev.lge.com` (IPv4 and IPv6). These
   are every server LG's updater (`/usr/sbin/update`) names.
2. **Switches LG's own update settings off**: *Automatic update* off and
   software updates disabled (`softwareUpdateEnable "false"`,
   `automaticUpdate "off"` in the settings category `support`). They are set
   again 2 minutes after boot, in case LG's start-up writes them back.
3. **Deletes update info LG already downloaded**
   (`/mnt/lg/cmn_data/swupdate/Image_Update_Info.xml`,
   `Package_Update_Info.xml`) and sets the flag LG itself writes when
   automatic updates are declined (`.disagreeAutoUpdate`).
4. **Closes LG's update screens** if they come up anyway: Software Update
   (`com.webos.app.softwareupdate`) and the webOS Re:New upgrade offer
   (`com.webos.app.renewupdate`). `update-guard.py` waits on the TV's
   foreground-app events; it does nothing in between.

## Why Homebrew Channel's block isn't enough

Found on LG G4 TVs on webOS 10.2 and 10.3 (webOS 25), which kept asking to
upgrade to webOS 26 although the block was on:

- It blocks only `snu`, `su`, `su-dev` and `su-ssl.lge.com`. The upgrade
  offer comes through **`nsu.lge.com`** (`luna://com.webos.service.update/getStatus`
  showed `platformUpgrade: true`, `nextPlatformVersion: 26.0` a minute after
  boot).
- It writes `softwareUpdateEnable` as a JSON `false`, but LG defines the
  setting as the words `"true"` / `"false"`. One minute after boot the
  setting read `"true"` again, and *Automatic update* was `on`, which the
  block doesn't touch at all.

## Updating on purpose

> **Not tested on a TV yet.** Locking is tested (LG G4, webOS 10.3: servers
> blocked, settings off, the Re:New upgrade screen closed 0.23 s after it
> appeared). Opening it for an update is not. If LG's Software Update closes
> by itself or finds no update while it should be open, check
> `ssh <tv> sh /var/lib/webosbrew/update-lock.sh status` (should say `open`),
> look at `/tmp/update-guard.log`, and please report it.

1. Check that the new firmware can still be rooted (Homebrew Channel's issues,
   [rootmy.tv](https://rootmy.tv)). If it can't, updating ends root and NYX.
2. NYX, Settings, **System Updates**, confirm. LG's Software Update opens;
   check for updates there. *Automatic update* stays off.
3. Restart the TV (or press **System Updates** again) to lock again.

Without NYX: `ssh <tv> sh /var/lib/webosbrew/update-lock.sh open`, update,
then reboot or run `... update-lock.sh close`.

## With the App Store switch

The [privacy lock](privacy-lock.md)'s App Store switch has to lift `snu` and
`su`, because LG's store uses them too. With the update lock, `nsu` and
`snu-dev` (which the store doesn't need) stay blocked meanwhile, the guard
still closes update screens, and leaving the store sets LG's update settings
again.

## How it works

`/etc/hosts` is on the TV's read-only system; the boot hook mounts a writable
copy over it (as Homebrew Channel's block did) and adds the line the App
Store switch keeps everything above. It runs as `55-` so it comes before the
privacy lock's `60-lg-ad-block`. Everything slow (settings, guard) runs in
the background, so the hook returns at once.

`update-lock.sh` commands: `apply` / `close` (lock), `open`, `status`,
`remove`; `boot`, `store` and `scrub` are for the boot hook and
`store-mode.sh`.

Code: `tv/update-lock.sh`, `tv/update-guard.py`, `tv/init.d/55-update-lock`,
the Settings row in `apps/tv-home/modules/updates/updates.js`.
