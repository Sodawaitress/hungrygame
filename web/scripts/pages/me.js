/* the last day of six months; the 31st becomes the last day of a shorter month */
const sixMonthsAfter = (start) => {
  const date = new Date(start + 'T12:00Z'),
    dayOfMonth = date.getUTCDate();
  date.setUTCMonth(date.getUTCMonth() + 6);
  if (date.getUTCDate() !== dayOfMonth) date.setUTCDate(0);
  return date.toISOString().slice(0, 10);
};

const isLive = (job) => (job.c.scout ? isOpen(job) : daysSince(job.c.checked) <= 7);

/* skills I do not have, by how many open jobs ask for them */
const gearToTrain = () => {
  const gear = {};
  for (const job of JOBS.filter(isLive))
    for (const skill of job.want.filter((skill) => !iHave(skill))) {
      const entry = (gear[skill] ??= { skill, count: 0, highest: 0 });
      entry.count++;
      entry.highest = Math.max(entry.highest, levelOf(job));
    }
  return Object.values(gear)
    .sort((one, other) => other.count - one.count || other.highest - one.highest)
    .slice(0, 3);
};

const trainingDays = () => {
  const endDate = sixMonthsAfter(state.train),
    totalDays = daysSince(state.train) - daysSince(endDate),
    dayNumber = Math.min(totalDays, daysSince(state.train) + 1);
  return [
    el(
      'p',
      {},
      daysSince(endDate) >= 0
        ? 'Six months are over. I go back in.'
        : `Day ${dayNumber} of ${totalDays}. It ends on ${shortDate(endDate)}.`,
    ),
    el('div', { className: 'xp' }, el('i', { style: `width:${(100 * dayNumber) / totalDays}%` })),
  ];
};

const startTrainingButton = () =>
  el(
    'button',
    {
      id: 'train',
      className: 'main',
      onclick: () =>
        updateAndFocus('trainend', () => {
          state.train = TODAY;
          saveState();
        }),
    },
    'Start today',
  );

/* asks once more before it stops */
const stopTrainingButton = () =>
  el(
    'button',
    {
      id: 'trainend',
      className: 'more',
      onclick: () => {
        if (!view.stop) {
          view = { ...view, stop: 1 };
          return updateAndFocus('trainend', () => {});
        }
        updateAndFocus('train', () => {
          state.train = '';
          view = { ...view, stop: 0 };
          saveState();
        });
      },
    },
    view.stop ? 'Stop for good?' : 'Stop training',
  );

const gearItem = ({ skill, count, highest }) => {
  const project = DATA.projects.find((project) => project.tag === skill),
    level = highest ? `, up to Lv ${highest}` : '';
  return el(
    'li',
    { className: 'need' },
    el('p', { className: 'name' }, DATA.have[skill]),
    el(
      'p',
      { className: 'meta' },
      `${countOf(count, 'monster')} ${count === 1 ? 'wears' : 'wear'} it${level}`,
    ),
    el(
      'div',
      { className: 'do' },
      project &&
        el(
          'button',
          { onclick: () => goTo({ p: 'build', b: project.id, from: { p: 'me' } }) },
          'Train',
        ),
      el(
        'button',
        {
          id: 'g-' + skill,
          onclick: () => updateAndFocus('n', () => toggleInList('have', skill)),
        },
        'I have it now',
      ),
    ),
  );
};

/* six months to level up in. The list is the gear I do not carry, by how many open monsters wear it */
const trainingPanel = () => {
  const gear = gearToTrain();
  return panel(
    el('h2', {}, 'Six months to level up'),
    state.train ? trainingDays() : startTrainingButton(),
    gear.length > 0 && [
      el('h3', {}, 'Gear to train for'),
      el('ul', { style: 'padding:0;margin:0' }, gear.map(gearItem)),
    ],
    state.train && stopTrainingButton(),
  );
};

const panel = (...children) => el('article', { className: 'panel in' }, children);

const row = (target, title, ...lines) =>
  el('li', {}, pageLink(target, { className: 'row' }, title, ...lines));

const doorsToMe = () =>
  el(
    'div',
    { className: 'mine2' },
    el(
      'button',
      { className: 'digs', onclick: () => goTo({ p: 'dig' }) },
      el('span', {}, 'What I am made of'),
      thingPicture('nut'),
    ),
    el(
      'button',
      { className: 'meets', onclick: () => goTo({ p: 'intro' }) },
      el('span', {}, 'Meet me'),
      placePicture(3),
    ),
    el(
      'button',
      { className: 'outs', onclick: () => goTo({ p: 'out' }) },
      el('span', {}, 'Out there'),
      placePicture(1),
    ),
  );

const skillsPanel = () => {
  const removeSkill = (skill) => {
    toggleInList('have', skill);
    const scroll = scrollY;
    render();
    scrollTo(0, scroll);
  };
  const skillButton = (skill) =>
    el(
      'button',
      {
        'aria-pressed': 'true',
        'aria-label': 'Remove ' + DATA.have[skill],
        onclick: () => removeSkill(skill),
      },
      DATA.have[skill] + ' ×',
    );
  if (!state.have.length)
    return panel(
      el('h2', {}, 'I come in with nothing'),
      el(
        'p',
        {},
        'I look around. A job wants something I have. I tap it, and I carry it from then on.',
      ),
    );
  return panel(
    el('h2', {}, `What I carry: ${state.have.length}`),
    el('div', { className: 'chips' }, state.have.map(skillButton)),
  );
};

const projectsPanel = () => {
  const started = DATA.projects.filter(stepsDone);
  return (
    started.length > 0 &&
    panel(
      el('h2', {}, 'What I am making'),
      el(
        'ul',
        { className: 'rows' },
        started.map((project) =>
          row(
            { p: 'build', b: project.id, from: { p: 'me' } },
            project.title,
            el('small', {}, `${stepsDone(project)} of ${project.steps.length} steps done`),
          ),
        ),
      ),
    )
  );
};

/* open jobs where I have most of what they list */
const jobsWithinReach = () => {
  const share = (job) => skillsMatched(job) / job.want.length;
  return JOBS.filter(
    (job) =>
      skillsMatched(job) &&
      isLive(job) &&
      (!job.auto || job.want.length > 2) &&
      !job.flags.includes('us'),
  )
    .sort((one, other) => share(other) - share(one) || skillsMatched(other) - skillsMatched(one))
    .slice(0, 5);
};

/* {a: 2, b: 1} of everything in the lists, the most frequent first */
const countedFrequentFirst = (lists) => {
  const counts = {};
  for (const item of lists.flat()) counts[item] = (counts[item] || 0) + 1;
  return Object.entries(counts).sort((one, other) => other[1] - one[1]);
};

const reachPanel = () => {
  const jobs = jobsWithinReach(),
    lacking = (job) => job.want.filter((skill) => !iHave(skill)),
    [mostMissing, times] = countedFrequentFirst(jobs.map(lacking))[0] || [];
  if (!jobs.length) return null;
  const jobRow = (job) => {
    const missing = lacking(job).map((skill) => DATA.have[skill]);
    return row(
      { p: 'role', r: job.id, from: { p: 'me' } },
      `${job.en} · ${job.c.name}`,
      el(
        'small',
        {},
        missing.length
          ? `I have ${skillsMatched(job)}. Missing: ${missing.join(', ')}`
          : 'I have everything they list',
      ),
      job.c.warn && el('small', {}, 'They check citizenship'),
    );
  };
  return panel(
    el('h2', {}, 'Close enough to hit'),
    el('ul', { className: 'rows' }, jobs.map(jobRow)),
    times > 1 && [
      el('h3', {}, 'What I lack'),
      el(
        'p',
        {},
        `${times} of these want the same thing. I don’t have it: ${DATA.have[mostMissing]}.`,
      ),
    ],
  );
};

/* what the jobs I chose have in common; `kind` is letters, such as 'CS', and each letter is one kind */
const patternPanel = () => {
  const tracked = JOBS.filter((job) => state.track[job.id] && job.kind),
    kinds = countedFrequentFirst(tracked.map((job) => [...job.kind])),
    common = kinds
      .filter(([, count]) => count > 1 && count === kinds[0][1])
      .map(([kind]) => DATA.kind[kind]);
  return (
    tracked.length > 0 &&
    panel(
      el('h2', {}, 'What I go after'),
      el(
        'p',
        {},
        common.length
          ? `They have this in common: ${common.join(', ')}.`
          : 'Too few to see a trail. I need more.',
      ),
      common.length > 0 &&
        el('p', { className: 'meta' }, 'Counted from the jobs I chose. Nothing else.'),
    )
  );
};

const likedPanel = () => {
  const liked = DATA.companies.filter((company) => state.heart.includes(company.id));
  return (
    liked.length > 0 &&
    panel(
      el('h2', {}, wording('What I picked a fight with', 'Where I stepped forward')),
      el(
        'ul',
        { className: 'rows' },
        liked.map((company) =>
          row({ p: 'co', c: company.id }, company.name, el('small', {}, company.hook)),
        ),
      ),
    )
  );
};

const whereItIsKept = () => {
  if (HAS_DATABASE) return 'Kept in the database on this computer.';
  return canStore
    ? 'Kept in this browser, on this device. Nowhere else.'
    : 'Nothing can be kept here. I close the page and it is gone.';
};

const copyPanel = () =>
  panel(
    el('p', {}, whereItIsKept()),
    el(
      'div',
      { className: 'go' },
      el('button', { id: 'out', onclick: downloadCopy }, 'Save a copy'),
      el('button', { id: 'in', onclick: uploadCopy }, 'Load a copy'),
    ),
    el('p', { className: 'gain', role: 'status' }, message),
  );

const mePage = () => [
  HAS_DATABASE && doorsToMe(),
  el(
    'div',
    { className: 'split stack' },
    el('div', { className: 'stack' }, mentorPanel(), scarList(), skillsPanel()),
    el(
      'div',
      { className: 'stack' },
      GAME_ON && trainingPanel(),
      projectsPanel(),
      reachPanel(),
      patternPanel(),
      likedPanel(),
      copyPanel(),
    ),
  ),
];
