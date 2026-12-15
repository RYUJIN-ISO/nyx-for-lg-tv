// System Updates switch for NYX (the update lock, see install.sh and
// tv/update-lock.sh): LG's firmware updates and update prompts are locked.
// Settings > System Updates opens them until the TV restarts (after a
// confirmation, since an update can take root away) and opens LG's Software
// Update; pressing it again locks at once. Without the lock on the TV the row
// doesn't appear.
(function () {
  var LOCK = '/var/lib/webosbrew/update-lock.sh';
  var state_ = { available: false, open: false };

  function load(cb) {
    exec('[ -f ' + LOCK + ' ] && sh ' + LOCK + ' status', function (res) {
      var out = (res.stdoutString || '').trim();
      state_.available = out === 'locked' || out === 'open';
      state_.open = out === 'open';
      if (cb) cb();
    });
  }

  function set(open) {
    exec('sh ' + LOCK + ' ' + (open ? 'open' : 'close'), function () {
      load(function () {
        refreshTop();
        if (open) launch({ id: 'com.webos.app.softwareupdate', params: {} });
      });
    });
  }

  function toggle() {
    if (state_.open) { set(false); return; }
    confirmSheet(t('updatesQ'), t('updatesWarn'), t('updatesYes'), function () { set(true); });
  }

  INFO.settings.lines.push({ en: 'System Updates: LG firmware updates stay locked until you open them (until the TV restarts). Opening is not tested on a TV yet', de: 'Systemupdates: LG-Firmware-Updates bleiben gesperrt, bis du sie öffnest (bis zum Neustart). Öffnen ist noch nicht auf einem TV getestet' });

  addModule({
    id: 'updates',
    strings: {
      en: { sysUpdates: 'System Updates', updatesLocked: 'Locked', updatesOpen: 'Open until restart',
        updatesQ: 'Allow LG system updates?', updatesYes: 'Allow until restart',
        updatesWarn: 'LG\'s Software Update opens. A firmware update can remove root, and NYX with it: check first that the new firmware can be rooted. Not tested on a TV yet: if Software Update closes by itself or finds nothing, the lock may still be on (see the Update lock page).' },
      de: { sysUpdates: 'Systemupdates', updatesLocked: 'Gesperrt', updatesOpen: 'Offen bis Neustart',
        updatesQ: 'LG-Systemupdates erlauben?', updatesYes: 'Bis zum Neustart erlauben',
        updatesWarn: 'LGs Software-Update öffnet sich. Ein Firmware-Update kann Root entfernen und NYX damit: prüfe vorher, ob die neue Firmware gerootet werden kann. Noch nicht auf einem TV getestet: schließt sich Software-Update von selbst oder findet nichts, ist die Sperre evtl. noch aktiv (siehe Seite Update-Sperre).' }
    },
    settingsOpen: function () { load(refreshTop); },
    settingsRows: function () {
      return state_.available ? [{ label: t('sysUpdates'), value: state_.open ? t('updatesOpen') : t('updatesLocked'), action: toggle }] : [];
    }
  });
})();
