// DTS as PCM for NYX (tv/dts-pcm.py, see install.sh): for sound systems on
// HDMI (e)ARC that go silent on DTS. While DTS plays the TV sends PCM; any
// other format passes through as set. Its Features switch is the watcher on
// the TV itself (it survives reboots). Without the script the module hides.
(function () {
  var SCRIPT = '/var/lib/webosbrew/dts-pcm.py';
  var state_ = { installed: false, on: false };

  function run(cmd, cb) {
    exec('[ -f ' + SCRIPT + ' ] && python3 ' + SCRIPT + ' ' + cmd, function (res) {
      var out = (res.stdoutString || '').trim();
      state_.installed = out === 'on' || out === 'off';
      state_.on = out === 'on';
      if (cb) cb();
    });
  }

  addModule({
    id: 'dtspcm',
    title: { en: 'DTS as PCM', de: 'DTS als PCM' },
    about: { en: 'For a soundbar or receiver on HDMI (e)ARC that stays silent with DTS: while DTS plays, the TV sends PCM (it decodes, surround stays). Everything else, Dolby Atmos too, passes through as set.',
             de: 'Für Soundbar oder Receiver an HDMI (e)ARC, die bei DTS stumm bleiben: Solange DTS läuft, sendet der TV PCM (er dekodiert, Surround bleibt). Alles andere, auch Dolby Atmos, geht wie eingestellt durch.' },
    available: function () { return state_.installed; },
    isOn: function () { return state_.on; },
    setOn: function (on) {
      state_.on = on;
      run(on ? 'enable' : 'disable', refreshTop);
    }
  });
  run('status');   // installed and on, before anyone opens Features
})();
