const downloadCopy = () => {
  const anchor = el('a', {
    href: URL.createObjectURL(
      new Blob([JSON.stringify({ app: 'hungrygame', day: TODAY, state: state })], {
        type: 'application/json',
      }),
    ),
    download: `hunger-game-${TODAY}.json`,
  });
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1e3);
};

const mergeCopy = (text) => {
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {}
  const incoming = parsed?.app === 'hungrygame' && parsed.state,
    listOf = (key) =>
      Array.isArray(incoming[key]) ? incoming[key].filter((item) => typeof item === 'string') : [],
    objectOf = (key) =>
      incoming[key] && typeof incoming[key] === 'object' && !Array.isArray(incoming[key])
        ? incoming[key]
        : {};
  if (!incoming) {
    message = 'That file did not come from this page.';
    return;
  }
  const union = (key) => [...new Set([...state[key], ...listOf(key)])];
  state = {
    ...state,
    have: union('have'),
    heart: union('heart'),
    pass: union('pass').filter((item) => !union('heart').includes(item)),
  };
  for (const key of [
    'track',
    'built',
    'eat',
    'why',
    'plan',
    'cards',
    'asks',
    'mine',
    'drafts',
    'hits',
    'later',
  ])
    state[key] = { ...objectOf(key), ...state[key] };
  if (!state.train && /^\d{4}-\d\d-\d\d$/.test(incoming.train)) state.train = incoming.train;
  saveState();
  message = 'Copy loaded. What I had here is still here.';
};

const uploadCopy = () => {
  const input = el('input', { type: 'file', accept: '.json,application/json' });
  input.onchange = async () => {
    mergeCopy(await input.files[0].text());
    render();
  };
  input.click();
};
