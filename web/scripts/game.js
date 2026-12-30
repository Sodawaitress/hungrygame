/* on your own computer every company is a monster. Its level is what the ad asks for, its coins are the pay in the ad, and only real steps hurt it */
const GAME_ON = HAS_DATABASE || /^(localhost|127\.0\.0\.1)$/.test(location.hostname);

const wording = (game, plain) => (GAME_ON ? game : plain);

const hashOf = (text) =>
  [...text].reduce(
    (hash, letter) => Math.imul(hash ^ letter.charCodeAt(0), 16777619) >>> 0,
    2166136261,
  );

const levelOf = (job) => {
  const mine = state.mine[job.id] || [],
    must = [...(job.needs || []), ...(job.licence || []), ...mine].filter((need) => need.must),
    count = Math.max(must.length, job.want.length, (job.need || []).length),
    flags = job.flags;
  if (
    !job.needs &&
    !mine.length &&
    !count &&
    !job.level &&
    !flags.includes('skill') &&
    !flags.includes('noexp')
  )
    return 0;
  return Math.max(
    1,
    Math.min(
      5,
      1 +
        (flags.includes('skill') || must.some((need) => need.group === 'years') ? 1 : 0) +
        (count >= 4) +
        (count >= 8) +
        (job.level === 'senior' ? 2 : 0) -
        (flags.includes('noexp') || job.level === 'entry' ? 1 : 0),
    ),
  );
};

/* the low end of the pay, as a day of work: 8 hours, 5 days, 260 days a year. A lump sum is not a day rate */
const dailyWage = (pay) => {
  const match = /(A?)\$\s?([\d.,]+)\s*(k?)(?:\s*–\s*(?:NZ|A)?\$?[\d.,]+\s*(k?))?/i.exec(pay || '');
  if (!match) return null;
  const amount = parseFloat(match[2].replace(/,/g, '')) * (match[3] || match[4] ? 1000 : 1),
    perDay = /an hour|\/h/.test(pay)
      ? 8
      : /per week/.test(pay)
        ? 0.2
        : /month/.test(pay) || amount < 30000
          ? 0
          : 1 / 260;
  return perDay ? { day: amount * perDay, cur: match[1].toUpperCase() + '$' } : null;
};

const coinCount = (job) => {
  if (!job.pay) return 0;
  const wage = dailyWage(job.pay);
  if (!wage) return 2;
  const yearly = wage.day * 260;
  return yearly < 52e3 ? 2 : yearly < 60e3 ? 3 : yearly < 75e3 ? 4 : yearly < 100e3 ? 6 : 8;
};

const payText = (job) =>
  job.pay
    ? `Drops ${job.pay.replace(/^(contractor|part time), (.*)$/i, (whole, kind, amount) => amount + ', ' + kind.toLowerCase())}`
    : 'Hides its coins.';

let lastHit = '';

const monsterCard = (company, job, ...extras) => {
  const stage = job ? state.track[job.id]?.stage || 0 : 0,
    art = scenePicture(company.scene, ...extras),
    svg = art.querySelector('svg');
  art.classList.add('foe');
  art.style.background = SCENES[company.scene][0];
  svg.setAttribute('viewBox', '60 0 280 210');
  svg.setAttribute('preserveAspectRatio', 'xMidYMax meet');
  svg.innerHTML =
    `<ellipse cx="200" cy="212" rx="170" ry="24" fill="#3a3330" opacity=".09"/>` +
    drawMonster(company, { lv: job ? levelOf(job) : 2, st: stage, gold: job ? coinCount(job) : 0 });
  if (job && lastHit.slice(1) === job.id) {
    art.classList.add('ouch');
    if (lastHit[0] === '$' && coinCount(job))
      art.append(
        el(
          'div',
          { className: 'rain', 'aria-hidden': 'true' },
          Array.from({ length: 14 }, (unused, index) =>
            el('i', { style: `left:${6 + index * 6.6}%;--d:${((index * 37) % 50) / 100}s` }),
          ),
        ),
      );
  }
  return art;
};

const levelTag = (job) =>
  el('span', { className: 'tag lv' }, levelOf(job) ? `Lv ${levelOf(job)}` : 'Lv ?');

/* what is left of it: a plate for each thing it wants that you do not carry or have no scar for, then five hearts, one for each real step */
const healthBar = (job) => {
  const stage = state.track[job.id]?.stage || 0,
    heartsLeft = stage === 6 ? 5 : 5 - stage,
    needs = needsOf(job).filter(
      (need) => need.must && need.group !== 'paper' && need.group !== 'years',
    ),
    plates = [...job.want, ...needs],
    platesLeft =
      job.want.length - skillsMatched(job) + needs.filter((need) => !cardFor(need.id)).length;
  return el(
    'p',
    {
      className: 'health',
      role: 'img',
      'aria-label': `${platesLeft} of ${plates.length} plates left, ${heartsLeft} of 5 hearts left`,
    },
    plates.map((plate, index) =>
      el('i', { className: 'plate' + (index < platesLeft ? '' : ' off') }),
    ),
    el(
      'span',
      { className: 'hearts' },
      [0, 1, 2, 3, 4].map((index) =>
        el('i', { className: 'heart' + (index < heartsLeft ? '' : ' off') }, icon('heart')),
      ),
    ),
  );
};

const workButton = (id, job) => {
  const daysWorked = state.hits[id] || [],
    wage = job && dailyWage(job.pay),
    wentToday = daysWorked.includes(TODAY);
  return [
    el(
      'button',
      {
        id: 'h-' + id,
        className: wentToday ? '' : 'main',
        'aria-pressed': String(wentToday),
        onclick: () =>
          updateAndFocus('h-' + id, () => {
            state.hits[id] = wentToday
              ? daysWorked.filter((date) => date !== TODAY)
              : [...daysWorked, TODAY];
            if (!state.hits[id].length) delete state.hits[id];
            else if (!wentToday) lastHit = '$' + id;
            saveState();
          }),
      },
      wentToday ? 'I went to work today' : 'Go to work',
    ),
    daysWorked.length > 0 &&
      el(
        'p',
        { className: 'purse', role: 'status' },
        wage
          ? `${countOf(daysWorked.length, 'day')} of work. ${wage.cur}${Math.round(wage.day * daysWorked.length).toLocaleString('en-NZ')} dropped, before tax.`
          : `${countOf(daysWorked.length, 'day')} of work.`,
      ),
  ];
};
