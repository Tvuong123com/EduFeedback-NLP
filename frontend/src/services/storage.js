const KEYS = {
  PREFS: 'edufeedback_prefs_v4',
  MOCK_MODE: 'edufeedback_mock_mode_v4',
  ADMIN_TOKEN: 'edufeedback_admin_token_v4',
  SAVED_ITEMS: 'edufeedback_saved_items_v4',
  AUN_CHECKLIST: 'edufeedback_aun_checklist_v4',
  RECENT_TRACK_IDS: 'edufeedback_recent_tracks_v4',
};

const DEFAULT_PREFS = {
  themeMode: 'light',
  reducedGlass: false,
  fontSize: 'md',
};

function safeRead(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function safeWrite(key, val) {
  try {
    if (val === null || val === undefined) {
      localStorage.removeItem(key);
    } else {
      localStorage.setItem(key, JSON.stringify(val));
    }
  } catch {
    // ignore storage quota errors
  }
}

export const storage = {
  getPreferences() {
    return { ...DEFAULT_PREFS, ...safeRead(KEYS.PREFS, {}) };
  },
  savePreferences(prefs) {
    safeWrite(KEYS.PREFS, prefs);
  },
  getMockMode() {
    const v = safeRead(KEYS.MOCK_MODE, null);
    return typeof v === 'boolean' ? v : false;
  },
  setMockMode(flag) {
    safeWrite(KEYS.MOCK_MODE, Boolean(flag));
  },
  getAdminToken() {
    return safeRead(KEYS.ADMIN_TOKEN, null);
  },
  setAdminToken(token) {
    safeWrite(KEYS.ADMIN_TOKEN, token);
  },
  getSavedItems() {
    return safeRead(KEYS.SAVED_ITEMS, []);
  },
  saveSavedItems(items) {
    safeWrite(KEYS.SAVED_ITEMS, items);
  },
  addSavedItem(item) {
    const curr = this.getSavedItems();
    const next = [{ id: `sv_${Date.now()}`, createdAt: new Date().toISOString(), ...item }, ...curr];
    this.saveSavedItems(next);
    return next;
  },
  getChecklist(fallback) {
    return safeRead(KEYS.AUN_CHECKLIST, fallback);
  },
  saveChecklist(items) {
    safeWrite(KEYS.AUN_CHECKLIST, items);
  },
  getRecentTracks() {
    return safeRead(KEYS.RECENT_TRACK_IDS, [1, 2]);
  },
  pushRecentTrack(id) {
    const num = Number(id);
    if (!num) return;
    const curr = this.getRecentTracks().filter((x) => x !== num);
    safeWrite(KEYS.RECENT_TRACK_IDS, [num, ...curr].slice(0, 6));
  },
};
