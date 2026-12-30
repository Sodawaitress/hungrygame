let state = {
  have: [],
  like: [],
  heart: [],
  pass: [],
  track: {},
  built: {},
  eat: {},
  why: {},
  plan: {},
  cards: {},
  asks: {},
  mine: {},
  drafts: {},
  hits: {},
  later: {},
  train: '',
};

let canStore = true;

const HAS_DATABASE = 'HG' in window;

let sending = Promise.resolve();

let saveFailed = false;

/* on my own computer the database is the truth, and only what changed is sent. What could not be saved stays in this browser and is sent again, so nothing typed is lost and two open tabs do not undo each other */
const isList = Array.isArray;

const copyOf = (value) => JSON.parse(JSON.stringify(value));

const isSame = (one, other) => JSON.stringify(one) === JSON.stringify(other);

const changesBetween = (before, after) => {
  const changes = {};
  for (const key in after) {
    if (key === 'like') continue;
    const was = before[key],
      is = after[key];
    if (isList(is)) {
      const added = is.filter((item) => !(was || []).includes(item)),
        removed = (was || []).filter((item) => !is.includes(item));
      if (added.length || removed.length) changes[key] = { add: added, del: removed };
    } else if (is && typeof is === 'object') {
      const updated = {},
        removed = Object.keys(was || {}).filter((item) => !(item in is));
      for (const item in is) if (!isSame(was?.[item], is[item])) updated[item] = is[item];
      if (removed.length || Object.keys(updated).length)
        changes[key] = { set: updated, del: removed };
    } else if ((was || '') !== is) changes[key] = { val: is };
  }
  return changes;
};

const applyChanges = (target, changes) => {
  for (const key in changes) {
    const change = changes[key];
    if ('val' in change) target[key] = change.val;
    else if (change.add) {
      target[key] = [
        ...new Set([
          ...(target[key] || []).filter((item) => !change.del.includes(item)),
          ...change.add,
        ]),
      ];
      const opposite = { heart: 'pass', pass: 'heart' }[key];
      if (opposite)
        target[opposite] = (target[opposite] || []).filter(
          (item) => !change.add.includes(item) || changes[opposite]?.add.includes(item),
        );
    } else {
      target[key] = { ...target[key], ...change.set };
      for (const item of change.del) delete target[key][item];
    }
  }
  return target;
};

const PENDING_PREFIX = 'xindong-due-';

const myPendingKey = PENDING_PREFIX + Date.now() + Math.random().toString(36).slice(2, 6);

let savedState = copyOf(state);

let retryTimer;

try {
  const kept = JSON.parse(localStorage.getItem('xindong') || '{}');
  if (!HAS_DATABASE) state = { ...state, ...kept };
  else {
    state = { ...state, ...(window.HG || {}) };
    savedState = copyOf(state);
    if (!localStorage.getItem('xindong-db')) {
      const p = changesBetween(state, { ...state, ...kept });
      for (const k in p)
        if (p[k].add) {
          p[k].del = [];
          const o = { heart: 'pass', pass: 'heart' }[k];
          if (o) p[k].add = p[k].add.filter((v) => !state[o].includes(v));
        } else if (p[k].set) {
          p[k].del = [];
          for (const v in p[k].set) if (v in state[k]) delete p[k].set[v];
        } else if (state[k]) delete p[k];
      applyChanges(state, p);
    }
    for (const k of Object.keys(localStorage)
      .filter((k) => k.startsWith(PENDING_PREFIX))
      .sort())
      applyChanges(state, JSON.parse(localStorage.getItem(k)));
  }
} catch {
  canStore = false;
}

const sendChanges = () => {
  const sentState = copyOf(state),
    changes = changesBetween(savedState, sentState);
  if (!Object.keys(changes).length) return;
  return fetch('/api/state', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })
    .then(
      (reply) => {
        saveFailed = !reply.ok;
        if (reply.ok) {
          savedState = sentState;
          try {
            localStorage.setItem('xindong-db', '1');
            for (const key of oldPendingKeys.splice(0)) localStorage.removeItem(key);
            const unsent = changesBetween(savedState, state);
            Object.keys(unsent).length
              ? localStorage.setItem(myPendingKey, JSON.stringify(unsent))
              : localStorage.removeItem(myPendingKey);
          } catch {}
        }
      },
      () => {
        saveFailed = true;
      },
    )
    .then(() => {
      const warning = $('off');
      if (warning) warning.hidden = !saveFailed;
      clearTimeout(retryTimer);
      if (saveFailed)
        retryTimer = setTimeout(() => {
          sending = sending.then(sendChanges);
        }, 4000);
    });
};

const oldPendingKeys = HAS_DATABASE
  ? Object.keys(localStorage).filter((key) => key.startsWith(PENDING_PREFIX))
  : [];

const saveState = () => {
  try {
    localStorage.setItem('xindong', JSON.stringify(state));
    if (HAS_DATABASE) {
      const changes = changesBetween(savedState, state);
      if (Object.keys(changes).length) localStorage.setItem(myPendingKey, JSON.stringify(changes));
    }
  } catch {
    canStore = false;
  }
  if (HAS_DATABASE) sending = sending.then(sendChanges);
};

addEventListener('pagehide', () => {
  if (HAS_DATABASE) saveState();
});

const toggleInList = (key, value) => {
  state[key] = state[key].includes(value)
    ? state[key].filter((item) => item !== value)
    : [...state[key], value];
  saveState();
};
