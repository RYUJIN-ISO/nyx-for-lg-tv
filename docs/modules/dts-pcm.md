# DTS as PCM

For a soundbar, receiver or audio box on HDMI (e)ARC that **stays silent with
DTS**, although it tells the TV it supports DTS. While DTS plays, the TV sends
PCM: it decodes the DTS itself, and surround stays (eARC carries multichannel
PCM). Every other format passes through as you set it, so Dolby Atmos still
reaches the sound system.

| | |
|---|---|
| Installer | **DTS as PCM** (`DTS_PCM`), off by default; only in the "everything" preset |
| Switch | Settings, Features, **DTS as PCM** (the watcher on the TV itself; survives reboots) |
| On the TV | `/var/lib/webosbrew/dts-pcm.py`, boot hook `init.d/88-dts-pcm`; `dts-pcm.saved` (your setting while PCM is on), `dts-pcm.disabled` (switched off); log `/tmp/dts-pcm.log` |
| Removed by | unticking it in `install.sh`: the watcher stops and your setting comes back |

## Do you need it?

Only if DTS is silent and everything else works. Typical case: the TV's
**Digital Sound Output** is on **Pass Through** (needed for Atmos to a sound
system), and DTS used to be converted on the way (the official Plex app has
the server convert DTS on LG TVs), but a player that sends the original
track (Plyn, for example) now passes DTS on to a box that can't play it. The
box may show a message like "eARC no support". Setting Digital Sound Output
to PCM by hand fixes DTS but ends Atmos for everything; this does it only
while DTS plays.

## How it works

The TV logs every audio start (`audiooutputd` ... `NL_SOUND`, with
`input_codec` and `sound_output`). `dts-pcm.py` follows `/var/log/messages`:

1. DTS (`input_codec` `dts...`) going to `external_arc`: it saves the current
   Digital Sound Output (`soundOutputDigital`, e.g. `passThrough`) and sets
   `pcm`. The change applies at once; at most the first moment is silent.
2. The next playback in any other format: it puts the saved value back, but
   only if it is still `pcm` (a value you chose meanwhile stays).
3. Switched off or removed: the same restore. After a reboot the saved value
   is still there and comes back with the next non-DTS playback.

Code: `tv/dts-pcm.py`, `tv/init.d/88-dts-pcm`,
`apps/tv-home/modules/dtspcm/dtspcm.js`.
