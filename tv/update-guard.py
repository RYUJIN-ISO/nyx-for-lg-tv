#!/usr/bin/env python3
# Update lock guard (started by update-lock.sh): closes LG's update screens
# (Software Update, the webOS Re:New upgrade offer) when they come up while
# updates are locked. Waits on the foreground-app subscription; no polling.
# Opening the lock (update-lock.sh open) lets them stay.
import json, os, subprocess, sys, time

OPEN = '/tmp/update-lock.open'
PID = '/tmp/update-guard.pid'
APPS = ('com.webos.app.softwareupdate', 'com.webos.app.renewupdate')
AM = 'luna://com.webos.applicationManager/'
LOG = '/tmp/update-guard.log'

def log(msg):
    with open(LOG, 'a') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')

def close(app):
    subprocess.run(['luna-send', '-n', '1', '-w', '3000', AM + 'closeByAppId', json.dumps({'id': app})],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log('closed ' + app)

def watch():
    p = subprocess.Popen(['luna-send', '-i', AM + 'getForegroundAppInfo', '{"subscribe":true}'],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    dec, buf = json.JSONDecoder(), ''
    try:
        while True:
            chunk = os.read(p.stdout.fileno(), 4096)
            if not chunk:
                return
            buf += chunk.decode('utf-8', 'replace')
            while True:
                buf = buf.lstrip()
                try:
                    msg, n = dec.raw_decode(buf)
                except ValueError:
                    break
                buf = buf[n:]
                app = msg.get('appId', '')
                if app in APPS and not os.path.exists(OPEN):
                    close(app)
    finally:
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
