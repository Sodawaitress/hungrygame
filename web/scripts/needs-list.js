/* next to each thing the ad asks for */
const rejectedMatches = new Set();

const jobPageOf = (job) => ({ p: 'role', r: job.id, from: view.from });

const setMyNeeds = (job, needs) => {
  if (needs.length) state.mine[job.id] = needs;
  else delete state.mine[job.id];
  saveState();
};

const removeNeedButton = (job, need) => {
  const mine = state.mine[job.id] || [];
  if (!mine.some((other) => other.id === need.id)) return null;
  const remove = () =>
    updateAndFocus('paste', () =>
      setMyNeeds(
        job,
        mine.filter((other) => other.id !== need.id),
      ),
    );
  return el('button', { 'aria-label': 'Remove ' + need.what, onclick: remove }, 'Remove');
};

/* I have a scar for this one */
const answeredNeed = (job, need, [key, card]) => {
  const here = jobPageOf(job),
    isUnfinished = card.raw.length < 3,
    hasTwoVersions = state.drafts[job.id + '|' + need.id]?.v?.[1];
  return [
    el(
      'button',
      {
        className: 'did',
        onclick: () =>
          goTo(
            isUnfinished ? { p: 'ask', n: need.id, from: here } : { p: 'card', k: key, from: here },
          ),
      },
      shorten(card.did),
    ),
    el(
      'div',
      { className: 'do' },
      el(
        'button',
        {
          id: 'q-' + need.id,
          onclick: () => goTo({ p: 'write', r: job.id, n: need.id, from: here }),
        },
        hasTwoVersions ? 'My two versions' : 'Sharpen it',
      ),
      removeNeedButton(job, need),
    ),
  ];
};

/* a scar of the same kind may answer this too */
const maybeAnswered = (job, need, [key, card]) => {
  const id = 'q-' + need.id,
    yes = () => updateAndFocus(id, () => updateCard(key, { needs: [...card.needs, need.id] })),
    no = () => updateAndFocus(id, () => rejectedMatches.add(key + need.id));
  return [
    el('p', { className: 'meta' }, 'Does this one count?'),
    el('p', {}, shorten(card.did)),
    el(
      'div',
      { className: 'do' },
      el('button', { id, onclick: yes }, 'Yes'),
      el('button', { onclick: no }, 'No'),
      removeNeedButton(job, need),
    ),
  ];
};

const openNeed = (job, need) => [
  state.asks[needKey(need)]?.s === 'none' && el('p', { className: 'meta' }, 'Not yet'),
  el(
    'div',
    { className: 'do' },
    el(
      'button',
      {
        id: 'q-' + need.id,
        onclick: () => goTo({ p: 'ask', n: need.id, from: jobPageOf(job) }),
      },
      'Answer',
    ),
    removeNeedButton(job, need),
  ),
];

const needAnswer = (job, need) => {
  if (need.group === 'paper' || need.group === 'years') {
    const remove = removeNeedButton(job, need);
    return remove && el('div', { className: 'do' }, remove);
  }
  const card = cardFor(need.id);
  if (card) return answeredNeed(job, need, card);
  const similar =
    need.group !== 'other' &&
    newestCards().find(
      ([key, card]) => card.group === need.group && !rejectedMatches.has(key + need.id),
    );
  return similar ? maybeAnswered(job, need, similar) : openNeed(job, need);
};

const needRow = (job, need) =>
  el(
    'li',
    { className: 'need' },
    el('p', { className: 'name' }, need.quote || need.what),
    needAnswer(job, need),
  );

/* an ad I pasted -> what it asks for. My own computer reads it by the daily rules; without it, every line counts as one demand */
const readPasted = async (text) => {
  if (!HAS_DATABASE) return [];
  try {
    const reply = await fetch('/api/read', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    return reply.ok ? await reply.json() : [];
  } catch {
    return [];
  }
};

const linesAsNeeds = (text, mine) => {
  const known = mine.map((need) => need.what),
    lines = text
      .split(/\n+/)
      .map((line) => line.replace(/^\s*(?:[-•*·–]|\d+[.)])\s*/, '').trim())
      .filter((line) => line.length >= 3 && line.length <= 300);
  return [...new Set(lines)]
    .filter((line) => !known.includes(line))
    .slice(0, Math.max(0, 20 - mine.length))
    .map((what) => ({ what, quote: what, must: true, group: 'other' }));
};

const pastePanel = (job) => {
  const fieldId = 'p-' + job.id,
    field = textArea(fieldId, 'Paste the ad, or the part that says what they want', 12000);
  const read = async () => {
    const pasted = field.value,
      mine = state.mine[job.id] || [],
      known = mine.map((need) => need.quote);
    useButton.disabled = HAS_DATABASE;
    const found = await readPasted(pasted),
      needs = found.length
        ? found.filter((need) => !known.includes(need.quote))
        : linesAsNeeds(pasted, mine),
      added = needs.map((need, index) => ({ id: `m-${Date.now()}-${index}`, ...need }));
    delete typedText[fieldId];
    view = { ...view, paste: 0 };
    updateAndFocus('paste', () => {
      if (added.length) setMyNeeds(job, [...mine, ...added]);
    });
  };
  const useButton = enableWhenFilled(
    field,
    el('button', { id: 'use', className: 'main', onclick: read }, 'Use this'),
  );
  return [field, el('div', { className: 'go' }, useButton)];
};

const openPasteButton = (job) =>
  el(
    'button',
    {
      id: 'paste',
      onclick: () => {
        view = { ...view, paste: 1 };
        updateAndFocus('p-' + job.id, () => {});
      },
    },
    'Paste what it asks for',
  );

const askedFor = (job) => {
  const needs = needsOf(job),
    required = needs.filter((need) => need.must),
    optional = needs.filter((need) => !need.must),
    onlyMentions = !job.needs && job.need?.length > 0,
    isUnread = !job.needs && !onlyMentions && !state.mine[job.id]?.length,
    row = (need) => needRow(job, need);
  return [
    el('h3', {}, onlyMentions ? 'What the ad asks for or mentions' : 'What the ad asks for'),
    onlyMentions &&
      el(
        'ul',
        {},
        job.need.map((text) => el('li', {}, text)),
      ),
    isUnread && el('p', {}, 'Not read here.'),
    job.needs && !needs.length && !job.licence?.length && el('p', {}, 'The ad does not say.'),
    required.length > 0 && el('ul', { style: 'padding:0;margin-top:8px' }, required.map(row)),
    optional.length > 0 && [
      el('h3', {}, 'Nice to have'),
      el('ul', { style: 'padding:0' }, optional.map(row)),
    ],
    job.licence?.length > 0 && [
      el('h3', {}, 'Licences and certificates'),
      el(
        'ul',
        {},
        job.licence.map((need) =>
          el('li', {}, need.quote || need.what, !need.must && ' (nice to have)'),
        ),
      ),
    ],
    !job.needs &&
      (view.paste
        ? pastePanel(job)
        : el(
            'div',
            { className: 'go' },
            isUnread &&
              el(
                'a',
                { className: 'btn', href: job.url, target: '_blank', rel: 'noopener' },
                'Original ad',
              ),
            openPasteButton(job),
          )),
  ];
};
