  // ---------------------------------------------------------------- progress backup & recovery
  //
  // Export/import: on Android through the system file picker (no permissions), in a browser
  // through a download link and a file input. Import and recovery always go through
  // progressStore.replaceAll(), which keeps the overwritten copies in quarantine first.

  const IMPORT_MAX_CHARS = 2_000_000;

  function exportProgress() {
    if (hostHas('exportProgress')) {
      hostCall('exportProgress'); // the wrapper writes what is on disk and answers via 'export'
      return;
    }
    try {
      const raw = progressStore.raw?.() || JSON.stringify(P);
      const url = URL.createObjectURL(new Blob([raw], { type: 'application/json' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = 'MHP-progress-' + new Date().toISOString().slice(0, 10) + '.json';
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setToast(t('exportSaved'));
    } catch (e) {
      reportError(e, 'export');
      setToast(t('exportFailed'));
    }
  }

  function importProgress() {
    if (S.teacher) return receiveImport('');
    if (hostHas('importProgress')) {
      hostCall('importProgress'); // answer arrives as 'import' or 'import-error'
      return;
    }
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'application/json,.json,text/plain';
    input.addEventListener('change', () => {
      const file = input.files?.[0];
      if (!file) return;
      if (file.size > IMPORT_MAX_CHARS * 2) return setToast(t('importBad'));
      file.text().then(receiveImport, e => {
        reportError(e, 'import.read');
        setToast(t('importFailed'));
      });
    });
    input.click();
  }

  /** Parses an imported file and asks for confirmation; nothing is written yet. */
  function receiveImport(text) {
    if (S.teacher) {
      // teacher mode is read-only: restoring would overwrite the learner's real progress
      setToast(S.lang === 'uk' ? 'У режимі викладача відновлення прогресу недоступне.' : 'Restoring progress is not available in instructor mode.');
      return;
    }
    let p;
    try {
      text = String(text).replace(/^﻿/, '');
      if (text.length > IMPORT_MAX_CHARS) throw Error('too large');
      p = JSON.parse(text);
    } catch {
      setToast(t('importBad'));
      return;
    }
    const known = Object.keys(defaults()).filter(k => p && typeof p === 'object' && k in p).length;
    const candidate = p && typeof p === 'object' ? { ...p } : null;
    if (candidate) delete candidate._wowProgress;
    if (candidate) for (const k of GAME_PROGRESS_KEYS) delete candidate[k]; // games removed 11.12.2026
    if (!candidate || known < 3 || !progressStore.validate(candidate)) {
      setToast(t('importBad'));
      return;
    }
    S.modal = {
      type: 'importConfirm',
      progress: candidate,
      summary: {
        nick: typeof candidate.nick === 'string' ? candidate.nick.slice(0, 24) : '',
        xp: Number(candidate.xp) || 0,
        controls: Object.values(candidate.controls || {}).filter(v => v === true).length,
      },
    };
    renderOverlay();
  }

  /** Replaces every stored copy with `progress` and reloads the in-memory profile. */
  function adoptReplacement(progress, doneMessage) {
    const r = progressStore.replaceAll(progress, quarantineProgress);
    if (!r.ok) {
      reportError(r.reason, 'replaceAll');
      setToast(t(r.reason === 'unsupported' ? 'newerData' : 'importFailed'), 6000);
      return false;
    }
    P = wowProfileWriter.adopt();
    P.settings = { ...defaults().settings, ...P.settings };
    sanitizeProgress(P);
    S.level = Math.min(4, Math.max(1, Number(P.level) || 1));
    S.lang = P.lang === 'en' ? 'en' : 'uk';
    S.session = null;
    S.modal = null;
    S.screen = P.nick ? 'home' : 'intro';
    render();
    if (doneMessage) setToast(t(doneMessage), 5000);
    return true;
  }

  /**
   * Start-up with blocked storage (see progressStore.load().blocked):
   * - a newer app version wrote the data → leave everything untouched and say so;
   * - a store cannot be read right now → keep the existing "not confirmed" warning;
   * - one good copy exists → repair the others from it automatically;
   * - no good copy → ask: start over or restore from a backup file.
   */
  function handleBlockedStart() {
    const d = progressStore.diagnose();
    if (d.unsupported) return setToast(t('newerData'), 8000);
    if (d.unavailable) return showProgressWarning();
    if (d.hasValid) {
      adoptReplacement(progressStore.load().progress, 'repaired');
      return;
    }
    S.modal = { type: 'progressDamaged' };
    renderOverlay();
  }

  onHostEvent('export', status => {
    if (status === 'saved') setToast(t('exportSaved'));
    else if (status !== 'cancelled') setToast(t('exportFailed'));
  });
  onHostEvent('import', receiveImport);
  onHostEvent('import-error', status => {
    if (status !== 'cancelled') setToast(t('importFailed'));
  });

  function backupPanel() {
    const version = hostCall('appVersion');
    return `<div class="panel"><h3>${esc(t('backupTitle'))}</h3><p class="muted tiny">${esc(t('backupNote'))}</p><div class="buttons"><button class="outline" data-act="exportProgress">${esc(t('exportBtn'))}</button><button class="outline" data-act="importProgress">${esc(t('importBtn'))}</button></div>${version ? `<p class="muted tiny">${esc(t('appVersion'))} ${esc(version)}</p>` : ''}</div>`;
  }

  function overlayBackup(m) {
    if (m.type === 'importConfirm') {
      const s = m.summary;
      return `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="importTitle"><h2 id="importTitle">${esc(t('importConfirmTitle'))}</h2><p>${esc(t('importConfirmText'))}</p><p class="muted tiny">${esc(s.nick || '—')} · ${s.xp} XP · ${s.controls}/32</p><div class="buttons"><button class="outline" data-act="cancelModal">${esc(t('back'))}</button><button class="bigbutton" data-act="confirmImport">${esc(t('importConfirm'))}</button></div></div>`;
    }
    if (m.type === 'progressDamaged') {
      return `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="damagedTitle"><h2 id="damagedTitle">${esc(t('damagedTitle'))}</h2><p>${esc(t('damagedText'))}</p><div class="buttons"><button class="outline" data-act="importProgress">${esc(t('importBtn'))}</button><button class="bigbutton" data-act="startFresh">${esc(t('damagedFresh'))}</button></div></div>`;
    }
    return null;
  }

  /** Actions for 16-actions.js; returns true when handled. */
  function backupAction(act) {
    switch (act) {
      case 'exportProgress':
        exportProgress();
        return true;
      case 'importProgress':
        importProgress();
        return true;
      case 'confirmImport':
        if (S.modal?.type === 'importConfirm') adoptReplacement(S.modal.progress, 'importDone');
        return true;
      case 'startFresh':
        adoptReplacement(defaults(), null);
        return true;
    }
    return false;
  }
