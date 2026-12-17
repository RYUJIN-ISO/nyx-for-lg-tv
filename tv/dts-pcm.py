#!/usr/bin/env python3
# DTS as PCM: for sound systems on HDMI (e)ARC that go silent on DTS although
# they claim to support it. While DTS plays and the sound goes to (e)ARC, the
# TV's Digital Sound Output is set to PCM (the TV decodes, multichannel stays);
# the next playback in any other format puts back what was set before (Pass
# Through, so Dolby Atmos still reaches the sound system).
# The TV logs every audio start (audiooutputd NL_SOUND, input_codec); this
# follows /var/log/messages, like the remote mapper. Deployed to
# /var/lib/webosbrew/dts-pcm.py; started at boot by init.d/88-dts-pcm.
#   start     run the watcher in the background (unless switched off)
#   enable    switch on and start      disable   switch off, stop, put back
#   status    print "on" or "off"      watch     the watcher itself
import json, os, re, signal, subprocess, sys, time

WB = '/var/lib/webosbrew'
OFF = WB + '/dts-pcm.disabled'
SAVED = WB + '/dts-pcm.saved'     # the setting before PCM; survives a reboot
PID = '/tmp/dts-pcm.pid'
LOG = '/tmp/dts-pcm.log'
MESSAGES = '/var/log/messages'
SETTINGS = 'luna://com.webos.settingsservice/'
SOUND = re.compile(r'audiooutputd.*NL_SOUND.*"input_codec":"([^"]*)".*"sound_output":"([^"]*)"')


def log(msg):
    with open(LOG, 'a') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


def luna(uri, params):
    r = subprocess.run(['luna-send', '-n', '1', '-w', '5000', uri, json.dumps(params)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        return json.loads(r.stdout.decode('utf-8', 'replace') or '{}')
    except ValueError:
        return {}


def current():
    r = luna(SETTINGS + 'getSystemSettings', {'category': 'sound', 'keys': ['soundOutputDigital']})
    return (r.get('settings') or {}).get('soundOutputDigital')


def put(value):
    luna(SETTINGS + 'setSystemSettings', {'category': 'sound', 'settings': {'soundOutputDigital': value}})


def restore():
    try:
        saved = open(SAVED).read().strip()
    except OSError:
        return
    os.remove(SAVED)
    # Only if it is still our PCM: a value someone chose since then stays.
    if saved and current() == 'pcm':
        put(saved)
        log('back to ' + saved)


def on_sound(codec, output):
    if codec.startswith('dts') and output.startswith('external_arc'):
        cur = current()
        if cur and cur != 'pcm' and not os.path.exists(SAVED):
            open(SAVED, 'w').write(cur)
            put('pcm')
            log('DTS on (e)ARC: PCM (was %s)' % cur)
    elif codec not in ('', 'none'):
        restore()


def running():
    try:
        pid = int(open(PID).read())
        return pid if b'dts-pcm' in open('/proc/%d/cmdline' % pid, 'rb').read() else 0
    except (OSError, ValueError):
        return 0


def watch():
    if running():
        return
    open(PID, 'w').write(str(os.getpid()))
    while not os.path.exists(OFF):
        tail = subprocess.Popen(['tail', '-n', '0', '-F', MESSAGES], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        last = None
        try:
            for raw in tail.stdout:
                m = SOUND.search(raw.decode('utf-8', 'replace'))
                if not m:
                    continue
                # Each change is logged several times: act once per new format.
                if m.groups() != last:
                    last = m.groups()
                    try:
                        on_sound(*last)
                    except Exception as e:
                        log('error: %r' % e)
        finally:
            tail.kill()
        time.sleep(5)


def start():
    if os.path.exists(OFF) or running():
        return
    subprocess.Popen(['setsid', 'python3', os.path.abspath(__file__), 'watch'],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stop():
    pid = running()
    if pid:
        try:
            os.killpg(pid, signal.SIGTERM)   # the watcher and its tail (setsid: own group)
        except OSError:
            os.kill(pid, signal.SIGTERM)
    try:
        os.remove(PID)
    except OSError:
        pass


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'start':
        start()
    elif cmd == 'watch':
        watch()
    elif cmd == 'enable':
        try:
            os.remove(OFF)
        except OSError:
            pass
        start()
        print('on')
    elif cmd == 'disable':
        open(OFF, 'w').close()
        stop()
        restore()
        print('off')
    elif cmd == 'status':
        print('off' if os.path.exists(OFF) else 'on')
    else:
        sys.stderr.write('usage: dts-pcm.py start|enable|disable|status\n')
        sys.exit(2)


if __name__ == '__main__':
    main()
