  // ---------------------------------------------------------------- host (Android wrapper)
  //
  // window.MHPAndroid is injected by the Android app (android/.../MainActivity.java). Every call
  // goes through hostCall(), so the same bundle runs in the 0.7 wrapper, in older wrappers that
  // lack a method, and in a plain browser (tests, previews).

  /** Small in-memory error log. Nothing ever leaves the device; it is shown only in debug tools. */
  const appLog = [];
  function reportError(error, where) {
    appLog.push({ at: Date.now(), where, message: String(error?.message || error) });
    if (appLog.length > 50) appLog.shift();
    if (window.WOW_DEBUG) console.warn('[WOW]', where, error);
  }

  function hostHas(name) {
    try {
      return typeof window.MHPAndroid?.[name] === 'function';
    } catch {
      return false;
    }
  }

  function hostCall(name, ...args) {
    if (!hostHas(name)) return undefined;
    try {
      return window.MHPAndroid[name](...args);
    } catch (e) {
      reportError(e, 'host.' + name);
      return undefined;
    }
  }

  let lastCanGoBack = null;
  /** Tells the wrapper whether the next system Back gesture belongs to the app or to Android. */
  function hostSetCanGoBack(value) {
    if (value === lastCanGoBack) return;
    lastCanGoBack = value;
    hostCall('setCanGoBack', value);
  }

  /** Events from the wrapper: export / import / import-error (see MainActivity.dispatchToWeb). */
  const hostListeners = {};
  function onHostEvent(type, listener) {
    (hostListeners[type] = hostListeners[type] || []).push(listener); // no «||=»: it needs WebView 85+
  }
  window.WOWHostEvents = {
    dispatch(type, payload) {
      for (const listener of hostListeners[type] || []) {
        try {
          listener(payload);
        } catch (e) {
          reportError(e, 'hostEvent.' + type);
        }
      }
    },
  };

  /**
   * Keeps one damaged or overwritten copy of progress so a mistake can still be undone by hand.
   * Stored locally only, one slot per store; a newer copy replaces the older one to respect
   * storage quotas.
   */
  function quarantineProgress(storeName, raw) {
    if (typeof raw !== 'string' || !raw) return;
    try {
      let all = {};
      try {
        all = JSON.parse(localStorage.getItem('wowQuarantineV1') || '{}') || {};
      } catch {
        all = {};
      }
      all[storeName] = { at: new Date().toISOString(), raw: raw.slice(0, 1_500_000) };
      localStorage.setItem('wowQuarantineV1', JSON.stringify(all));
    } catch (e) {
      reportError(e, 'quarantine');
    }
  }
