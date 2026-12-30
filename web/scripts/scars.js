/* ---- what you have done, as cards. nextNeed, askBack and diff come from the spec as they are */
const pickNextNeed = (needs, myJobs, cards, answers, now) => {
  const groups = {};
  for (const need of needs) {
    if (!myJobs.has(need.job) || need.group === 'years' || need.group === 'paper') continue;
    const key = need.group === 'other' ? 'other:' + need.id : need.group;
    groups[key] ??= { k: key, cos: new Set(), must: 0, list: [] };
    groups[key].cos.add(need.co);
    groups[key].must += need.must ? 1 : 0;
    groups[key].list.push(need);
  }
  const daysAgo = (date) => (Date.parse(now) - Date.parse(date)) / 864e5,
    isAnswered = (key) =>
      cards.some((card) => card.group === key || card.needs.some((id) => key === 'other:' + id));
  return (
    Object.values(groups)
      .filter(
        (group) =>
          !isAnswered(group.k) &&
          !(answers[group.k]?.s === 'none' && group.cos.size <= answers[group.k].n) &&
          !(answers[group.k]?.s === 'later' && daysAgo(answers[group.k].at) < 7),
      )
      .sort(
        (one, other) =>
          other.cos.size - one.cos.size || other.must - one.must || (one.k < other.k ? -1 : 1),
      )
      .map((group) => ({
        key: group.k,
        companies: group.cos.size,
        cos: [...group.cos],
        need: group.list.sort(
          (one, other) =>
            other.must - one.must ||
            one.what.length - other.what.length ||
            (one.id < other.id ? -1 : 1),
        )[0],
      }))[0] || null
  );
};

const numbersIn = (text) => text.match(/\d+(?:[.,]\d+)*/g) || [];

const lower = (text) => text.toLowerCase();

const askBack = (text, card, job) => {
  const known = lower([card.did, card.how, card.result || '', job.title, job.need].join(' ')),
    unknown = numbersIn(text).find((number) => !numbersIn(known).includes(number));
  if (unknown) return { k: 'number', q: `Where does ${unknown} come from?` };
  if (!/\bI\b/.test(text)) return { k: 'self', q: 'Where are you in this?' };
  const isMentioned = (word) => lower(text).includes(word),
    resultWords = lower(card.result || '')
      .split(/[^a-z0-9]+/)
      .filter((word) => word.length > 3 || /\d/.test(word));
  if (resultWords.length && !resultWords.some(isMentioned))
    return {
      k: 'result',
      q: `Your scar says “${card.result}” You left it out. Does it belong here?`,
    };
  if (!card.result && !numbersIn(text).length)
    return { k: 'much', q: 'How many, how much or how often?' };
  if (!isMentioned(lower(job.company))) return { k: 'why', q: `Why ${job.company}?` };
  return { k: 'cut', q: 'One sentence is dead weight. Which?' };
};

const wordDiff = (before, after) => {
  const oldWords = before.split(/\s+/).filter(Boolean),
    newWords = after.split(/\s+/).filter(Boolean),
    lengths = Array.from(
      { length: oldWords.length + 1 },
      () => new Uint16Array(newWords.length + 1),
    );
  for (let row = oldWords.length; row--;)
    for (let column = newWords.length; column--;)
      lengths[row][column] =
        oldWords[row] === newWords[column]
          ? lengths[row + 1][column + 1] + 1
          : Math.max(lengths[row + 1][column], lengths[row][column + 1]);
  const oldMarks = [],
    newMarks = [];
  let row = 0,
    column = 0;
  while (row < oldWords.length || column < newWords.length) {
    if (row < oldWords.length && column < newWords.length && oldWords[row] === newWords[column]) {
      oldMarks.push([oldWords[row++], 0]);
      newMarks.push([newWords[column++], 0]);
    } else if (
      column >= newWords.length ||
      (row < oldWords.length && lengths[row + 1][column] >= lengths[row][column + 1])
    )
      oldMarks.push([oldWords[row++], 1]);
    else newMarks.push([newWords[column++], 1]);
  }
  return [oldMarks, newMarks];
};

const needsOf = (job) =>
  [...(job.needs || []), ...(state.mine[job.id] || [])].map((need) => ({
    ...need,
    job: job.id,
    co: job.c.id,
    firm: job.c.name,
    title: job.en,
  }));

const needKey = (need) => (need.group === 'other' ? 'other:' + need.id : need.group);

const jobsOnMyList = () =>
  JOBS.filter((job) => state.heart.includes(job.c.id) || state.track[job.id]?.stage < 2);

const allNeeds = () => jobsOnMyList().flatMap(needsOf);

const findNeed = (id) => {
  for (const job of JOBS) {
    const need = needsOf(job).find((need) => need.id === id);
    if (need) return need;
  }
  for (const [jobId, needs] of Object.entries(state.mine)) {
    const need = needs.find((need) => need.id === id);
    if (need)
      return {
        ...need,
        job: jobId,
        co: '',
        firm: state.track[jobId]?.co || '',
        title: state.track[jobId]?.t || '',
      };
  }
};

const nextQuestion = () =>
  pickNextNeed(
    allNeeds(),
    new Set(jobsOnMyList().map((job) => job.id)),
    Object.values(state.cards),
    state.asks,
    TODAY,
  );

const newestCards = () =>
  Object.entries(state.cards).sort((one, other) => (other[0] > one[0] ? 1 : -1));

const cardFor = (id) => newestCards().find(([, card]) => card.needs.includes(id));

const shorten = (text) => (text.length > 80 ? text.slice(0, 79).trimEnd() + '…' : text);

const updateCard = (key, changes) => {
  state.cards[key] = { ...state.cards[key], ...changes };
  saveState();
};

const needQuote = (need) =>
  el('p', { className: 'said' }, el('b', {}, need.quote || need.what), need.firm);

/* see one, write one, improve one */
const companyShortName = (text) =>
  text
    .replace(/\b(?:Limited|Ltd|NZ)\b\.?/gi, '')
    .replace(/\s+/g, ' ')
    .trim();
