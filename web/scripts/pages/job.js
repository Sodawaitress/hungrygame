/* the employer's own line opens the page, exactly as it stands in the ad; in my own copy I can carry words away from it */
const adLinkTo = (opening) =>
  opening.url +
  (opening.url.includes('#')
    ? ''
    : '#:~:text=' + encodeURIComponent(opening.line.replace(/[.!?]$/, '')).replace(/-/g, '%2D'));

const openingLine = (opening, name) => {
  if (!opening?.line) return null;
  const actions = el('div', { className: 'do' }),
    words = opening.line.split(/\s+/);
  let from = -1,
    to = -1;
  const buttons = words.map((word, index) =>
    HAS_DATABASE
      ? el(
          'button',
          {
            type: 'button',
            onclick: () => {
              if (from < 0 || from !== to || index === from) {
                if (index === from && from === to) from = to = -1;
                else from = to = index;
              } else {
                to = Math.max(from, index);
                from = Math.min(from, index);
                if (to - from > 3) from = to = index;
              }
              pick();
            },
          },
          word,
        )
      : word,
  );
  const pick = () => {
    buttons.forEach((button, index) =>
      button.setAttribute('aria-pressed', index >= from && index <= to && from >= 0),
    );
    if (from < 0) return actions.replaceChildren();
    const phrase = words
        .slice(from, to + 1)
        .join(' ')
        .replace(/^[^\p{L}]+|[^\p{L}]+$/gu, ''),
      status = el('span', { role: 'status' }),
      takeButton = el(
        'button',
        {
          onclick: async () => {
            takeButton.disabled = true;
            try {
              const pantry = await callApi('/api/pantry', {
                word: from === 0 ? phrase[0].toLowerCase() + phrase.slice(1) : phrase,
                met: { who: name, text: opening.line, url: opening.url },
              });
              for (const papers of Object.values(PAPERS)) if (papers) papers.pantry = pantry;
              status.textContent = 'In my pantry';
            } catch {
              takeButton.disabled = false;
              status.textContent = 'It did not go in. I try again.';
            }
          },
        },
        `I take “${phrase}”`,
      );
    actions.replaceChildren(takeButton, status);
  };
  return el(
    'figure',
    { className: 'say' },
    el(
      'blockquote',
      { lang: 'en' },
      buttons.flatMap((button, index) => (index ? [' ', button] : [button])),
    ),
    el('figcaption', {}, externalLink('In their ad', adLinkTo(opening))),
    actions,
  );
};

const jobFacts = (job) =>
  [
    [wording('Drops', 'Pay'), job.pay || (job.c.scout ? '' : 'Not in the ad')],
    [
      'Closes',
      job.deadline ? shortDate(job.deadline) : job.c.scout ? 'Date not seen' : 'No date in the ad',
    ],
    ['Posted', job.posted && howLongAgo(job.posted)],
    ['Where', job.where.join(', ')],
    ['Kind', job.cat],
  ].filter(([, value]) => value);

const whoCanApply = (job) => {
  if (job.who) return `“${job.who}”`;
  if (job.who === '') return 'The ad does not say. I ask before I apply.';
  const flag = job.flags.find((flag) => ['residents', 'nzbased', 'ask'].includes(flag));
  return flag ? FLAGS[flag][0] + '.' : 'Not read here. The original ad has it.';
};

const whatIDoThere = (job) =>
  job.do
    ? [
        el('h3', {}, 'What I do there'),
        el(
          'ul',
          {},
          job.do.map((text) => el('li', {}, text)),
        ),
        job.note && el('p', { className: 'meta', style: 'margin-top:8px' }, job.note),
      ]
    : el(
        'p',
        {},
        job.needs
          ? 'What the days are like: the original ad has it.'
          : 'The days, the people they want: it’s all in the original ad.',
      );

const theJob = (job) =>
  el(
    'article',
    { className: 'panel in' },
    GAME_ON && [monsterCard(job.c, job), healthBar(job)],
    openingLine(job.c.say, job.c.name),
    el('h2', {}, job.en),
    el('p', { className: 'name' }, job.c.name),
    job.hook && el('p', { style: 'margin-top:10px' }, job.hook),
    jobTags(job, 1),
    el(
      'dl',
      { className: 'facts' },
      jobFacts(job).map(([label, value]) => [el('dt', {}, label), el('dd', {}, value)]),
    ),
    el('p', { className: 'meta' }, lastSeenText(job.eye !== undefined ? job : job.c)),
    job.c.warn && el('p', { className: 'warn' }, job.c.warn),
    el(
      'p',
      { className: 'links' },
      externalLink('Original ad', job.url),
      job.c.site && externalLink('Company website', job.c.site),
    ),
    el('h3', {}, 'Who can apply'),
    el('p', {}, whoCanApply(job)),
    whatIDoThere(job),
    askedFor(job),
  );

/* taking a skill also counts for every other job that wants it */
const tapSkill = (job, skill) => {
  const isNew = !iHave(skill),
    name = DATA.have[skill];
  toggleInList('have', skill);
  skillNote = '';
  if (isNew) {
    lastHit = '!' + job.id;
    const others = JOBS.filter((other) => other.id !== job.id && other.want.includes(skill)).sort(
        (one, other) => one.auto - other.auto,
      ),
      examples = others.slice(0, 2).map((other) => other.en + ' at ' + other.c.name);
    skillNote = others.length
      ? `${name} also counts for ${countOf(others.length, 'other job')}, such as ${examples.join(' and ')}.`
      : `${name}. Mine.`;
  }
  updateAndFocus('w-' + skill, () => {});
};

const skillsWanted = (job) => {
  const missing = job.want.filter((skill) => !iHave(skill)).length,
    owned = job.want.length - missing,
    tally = missing
      ? `I have ${owned}. ${missing} missing.`
      : 'I have all of it. That does not make me safe.';
  return [
    el('h3', {}, wording('What it wants from me', 'What do I carry?')),
    el(
      'p',
      { className: 'meta' },
      wording('I tap what I carry. A plate breaks.', 'I take what is mine.'),
    ),
    el(
      'div',
      { className: 'chips' },
      job.want.map((skill) =>
        el(
          'button',
          {
            id: 'w-' + skill,
            'aria-pressed': String(iHave(skill)),
            onclick: () => tapSkill(job, skill),
          },
          DATA.have[skill],
        ),
      ),
    ),
    el('p', { className: 'gain', role: 'status' }, skillNote || (owned ? tally : '')),
  ];
};

const platePicker = (job) => {
  const plates = platesOf(job),
    toggle = (plate) =>
      updateAndFocus('e-' + plate, () => {
        state.eat[job.id] = plates.includes(plate)
          ? plates.filter((other) => other !== plate)
          : [...plates, plate];
        saveState();
      });
  return [
    el('h3', {}, 'Which plate?'),
    el(
      'div',
      { className: 'eat', style: 'margin:0' },
      Object.entries(PLATES).map(([plate, name]) =>
        el(
          'button',
          {
            id: 'e-' + plate,
            'aria-pressed': String(plates.includes(plate)),
            onclick: () => toggle(plate),
          },
          plateIcon(plate),
          name,
        ),
      ),
    ),
  ];
};

const projectHint = (project) =>
  el(
    'article',
    { className: 'panel in' },
    el('h3', {}, 'Something they can’t ignore'),
    el('p', {}, project.lead),
    el(
      'button',
      {
        id: 'build',
        className: 'more',
        onclick: () => goTo({ p: 'build', b: project.id, from: view }),
      },
      stepsDone(project)
        ? `My project. ${stepsDone(project)} of ${project.steps.length} steps done`
        : project.title,
    ),
  );

const afterThisJob = (job) =>
  el(
    'article',
    { className: 'panel in' },
    job.up && [
      el('h3', {}, 'If I last'),
      job.up.length
        ? [
            el('p', {}, 'They want these too, right now. This is what the next level costs:'),
            el(
              'p',
              { className: 'links' },
              job.up.map((step) => el('div', {}, externalLink(step.t, step.url))),
            ),
          ]
        : el('p', {}, 'Nothing higher is open here right now.'),
    ],
    job.route && [el('h3', {}, 'If I want to stay in New Zealand'), el('p', {}, job.route)],
  );

const fightButton = (job) => {
  const entry = state.track[job.id];
  if (entry?.stage)
    return el(
      'button',
      { id: 'like', className: 'main', onclick: () => goTo({ p: 'week' }) },
      `${STAGES[entry.stage]}. I look`,
    );
  const toggle = () =>
    updateAndFocus('like', () => {
      if (entry) delete state.track[job.id];
      else state.track[job.id] = trackEntry(job);
      saveState();
    });
  return el(
    'button',
    {
      id: 'like',
      className: entry ? '' : 'main',
      'aria-pressed': String(!!entry),
      onclick: toggle,
    },
    entry
      ? wording('Fighting. Let go', 'Mine. Tap to let go')
      : wording('Fight it', 'I want this one'),
  );
};

const jobPage = () => {
  const job = JOBS.find((job) => job.id === view.r);
  if (!job) return weekPage();
  const cameFrom = PAGE_NAMES[view.from?.p],
    project = projectFor(job);
  return [
    backButton(
      cameFrom || job.c.name,
      cameFrom ? view.from : { p: 'co', c: job.c.id, all: view.from?.all },
    ),
    el(
      'div',
      { className: 'split read stack' },
      theJob(job),
      el(
        'div',
        { className: 'stack' },
        el(
          'article',
          { className: 'panel in' },
          job.want.length > 0 && skillsWanted(job),
          superLikeButton('super', job),
          sendPanel(job),
          platePicker(job),
        ),
        project && projectHint(project),
        (job.up || job.route) && afterThisJob(job),
      ),
    ),
    el('div', { className: 'bar two-up' }, fightButton(job), nextButton()),
  ];
};
