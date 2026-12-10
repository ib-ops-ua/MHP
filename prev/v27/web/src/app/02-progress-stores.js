  const progressStores = [];
  if (bridgePresent)
    progressStores.push({
      name: 'android',
      read: () => window.MHPAndroid.readProgress(), // throws = unavailable, never "empty"
      write: v => window.MHPAndroid.writeProgress(v),
    });
  progressStores.push({
    name: 'local',
    read: () => window.localStorage.getItem(key),
    write: v => window.localStorage.setItem(key, v),
  });
  const progressStore = createProgressProtection({ defaults, stores: progressStores });
  ('use strict');
