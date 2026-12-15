#!/usr/bin/env python3
# Update lock guard (started by update-lock.sh). While updates are locked it
# closes:
#  - LG's update screens: Software Update and the webOS Re:New app;
#  - the updater's "upgrade now" alert. LG's updater also checks through LG's
#    general smart-TV server (getServerType "sdp"), which can't be blocked
#    without breaking apps, and it does so before Homebrew Channel runs the
#    boot hooks: the alert (modal, "You can upgrade the OS from webOS 25 to
#    webOS 26") then comes about 30 s after power-on.
# Waits on two subscriptions (foreground app, new alerts); no polling.
# Opening the lock (update-lock.sh open) lets all of it through.
import json, os, select, subprocess, time

OPEN = '/tmp/update-lock.open'
PID = '/tmp/update-guard.pid'
LOG = '/tmp/update-guard.log'
APPS = ('com.webos.app.softwareupdate', 'com.webos.app.renewupdate')
AM = 'luna://com.webos.applicationManager/'
NOTI = 'luna://com.webos.notification/'
UPDATER = 'com.webos.service.update'
# An updater alert is an update offer when one of its buttons starts an update
# or opens the Re:New app. Other updater alerts (update finished, USB) stay.
OFFER = ('com.webos.service.update/startUpdate', 'com.webos.app.renewupdate')


def log(msg):
    with open(LOG, 'a') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


def luna(uri, params):
    subprocess.run(['luna-send', '-n', '1', '-w', '3000', uri, json.dumps(params)],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def locked():
    return not os.path.exists(OPEN)


def on_app(msg):
    app = msg.get('appId', '')
    if app in APPS and locked():
        luna(AM + 'closeByAppId', {'id': app})
        log('closed ' + app)


def on_alert(msg):
    if msg.get('alertAction') != 'open':
        return
    info = msg.get('alertInfo') or {}
    if not str(info.get('sourceId', '')).startswith(UPDATER):
        return
    text = json.dumps(info.get('buttons', []))
    if any(o in text for o in OFFER) and locked():
        luna(NOTI + 'closeAlert', {'alertId': info.get('alertId', '')})
        log('closed update alert: ' + str(info.get('message', ''))[:120])


def subscribe(uri):
    return subprocess.Popen(['luna-send', '-i', uri, '{"subscribe":true}'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)


def watch():
    procs = {subscribe(AM + 'getForegroundAppInfo'): on_app,
             subscribe(NOTI + 'getAlertNotification'): on_alert}
    bufs = {p: '' for p in procs}
    dec = json.JSONDecoder()
    try:
        while True:
            ready = select.select([p.stdout for p in procs], [], [])[0]
            for p in procs:
                if p.stdout not in ready:
                    continue
                chunk = os.read(p.stdout.fileno(), 65536)
                if not chunk:
                    return          # one subscription ended: start both again
                bufs[p] += chunk.decode('utf-8', 'replace')
                while True:
                    bufs[p] = bufs[p].lstrip()
                    try:
                        msg, n = dec.raw_decode(bufs[p])
                    except ValueError:
                        break
                    bufs[p] = bufs[p][n:]
                    try:
                        procs[p](msg)
                    except Exception as e:
                        log('error: %r' % e)
    finally:
        for p in procs:
            p.kill()


def main():
    # One guard at a time.
    try:
        old = int(open(PID).read())
        if old != os.getpid() and b'update-guard' in open('/proc/%d/cmdline' % old, 'rb').read():
            return
    except (OSError, ValueError):
        pass
    open(PID, 'w').write(str(os.getpid()))
    while True:          # luna-send can end (bus restarts): subscribe again
        watch()
        time.sleep(5)


if __name__ == '__main__':
    main()
