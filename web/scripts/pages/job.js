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

const jobPage = () => {
  const job = JOBS.find((job) => job.id === view.r);
  if (!job) return weekPage();
  const entry = state.track[job.id],
    missing = job.want.filter((skill) => !iHave(skill)),
    owned = job.want.length - missing.length;
  const facts = [
    [wording('Drops', 'Pay'), job.pay || (job.c.scout ? '' : 'Not in the ad')],
    [
      'Closes',
      job.deadline ? shortDate(job.deadline) : job.c.scout ? 'Date not seen' : 'No date in the ad',
    ],
    ['Posted', job.posted && howLongAgo(job.posted)],
    ['Where', job.where.join(', ')],
    ['Kind', job.cat],
  ].filter((row) => row[1]);
  return [
    backButton(
      PAGE_NAMES[view.from?.p] || job.c.name,
      PAGE_NAMES[view.from?.p] ? view.from : { p: 'co', c: job.c.id, all: view.from?.all },
    ),
    el(
      'div',
      { className: 'split read stack' },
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
          facts.map(([label, value]) => [el('dt', {}, label), el('dd', {}, value)]),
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
        job.who
          ? el('p', {}, `“${job.who}”`)
          : el(
              'p',
              {},
              job.who === ''
                ? 'The ad does not say. I ask before I apply.'
                : job.flags
                    .filter((flag) => ['residents', 'nzbased', 'ask'].includes(flag))
                    .map((row) => FLAGS[row][0] + '.')[0] ||
                    'Not read here. The original ad has it.',
            ),
        !job.do &&
          el(
            'p',
            {},
            job.needs
              ? 'What the days are like: the original ad has it.'
              : 'The days, the people they want: it’s all in the original ad.',
          ),
        job.do && [
          el('h3', {}, 'What I do there'),
          el(
            'ul',
            {},
            job.do.map((text) => el('li', {}, text)),
          ),
          job.note && el('p', { className: 'meta', style: 'margin-top:8px' }, job.note),
        ],
        askedFor(job),
      ),
      el(
        'div',
        { className: 'stack' },
        el(
          'article',
          { className: 'panel in' },
          job.want.length > 0 && [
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
                    onclick: () => {
                      const add = !iHave(skill);
                      toggleInList('have', skill);
                      if (add) lastHit = '!' + job.id;
                      const others = JOBS.filter(
                        (other) => other.id !== job.id && other.want.includes(skill),
                      ).sort((one, other) => one.auto - other.auto);
                      skillNote = add
                        ? others.length
                          ? `${DATA.have[skill]} also counts for ${countOf(others.length, 'other job')}, such as ${others
                              .slice(0, 2)
                              .map((other) => other.en + ' at ' + other.c.name)
                              .join(' and ')}.`
                          : `${DATA.have[skill]}. Mine.`
                        : '';
                      updateAndFocus('w-' + skill, () => {});
                    },
                  },
                  DATA.have[skill],
                ),
              ),
            ),
            el(
              'p',
              { className: 'gain', role: 'status' },
              skillNote ||
                (owned
                  ? missing.length
                    ? `I have ${owned}. ${missing.length} missing.`
                    : 'I have all of it. That does not make me safe.'
                  : ''),
            ),
          ],
          superLikeButton('super', job),
          sendPanel(job),
          el('h3', {}, 'Which plate?'),
          el(
            'div',
            { className: 'eat', style: 'margin:0' },
            Object.entries(PLATES).map(([plate, name]) =>
              el(
                'button',
                {
                  id: 'e-' + plate,
                  'aria-pressed': String(platesOf(job).includes(plate)),
                  onclick: () =>
                    updateAndFocus('e-' + plate, () => {
                      const one = platesOf(job);
                      state.eat[job.id] = one.includes(plate)
                        ? one.filter((other) => other !== plate)
                        : [...one, plate];
                      saveState();
                    }),
                },
                plateIcon(plate),
                name,
              ),
            ),
          ),
        ),
        projectFor(job) &&
          el(
            'article',
            { className: 'panel in' },
            el('h3', {}, 'Something they can’t ignore'),
            el('p', {}, projectFor(job).lead),
            el(
              'button',
              {
                id: 'build',
                className: 'more',
                onclick: () => goTo({ p: 'build', b: projectFor(job).id, from: view }),
              },
              stepsDone(projectFor(job))
                ? `My project. ${stepsDone(projectFor(job))} of ${projectFor(job).steps.length} steps done`
                : projectFor(job).title,
            ),
          ),
        (job.up || job.route) &&
          el(
            'article',
            { className: 'panel in' },
            job.up && [
              el('h3', {}, 'If I last'),
              job.up.length
                ? [
                    el(
                      'p',
                      {},
                      'They want these too, right now. This is what the next level costs:',
                    ),
                    el(
                      'p',
                      { className: 'links' },
                      job.up.map((step) => el('div', {}, externalLink(step.t, step.url))),
                    ),
                  ]
                : el('p', {}, 'Nothing higher is open here right now.'),
            ],
            job.route && [el('h3', {}, 'If I want to stay in New Zealand'), el('p', {}, job.route)],
          ),
      ),
    ),
    el(
      'div',
      { className: 'bar two-up' },
      entry?.stage
        ? el(
            'button',
            { id: 'like', className: 'main', onclick: () => goTo({ p: 'week' }) },
            `${STAGES[entry.stage]}. I look`,
          )
        : el(
            'button',
            {
              id: 'like',
              className: entry ? '' : 'main',
              'aria-pressed': String(!!entry),
              onclick: () =>
                updateAndFocus('like', () => {
                  entry ? delete state.track[job.id] : (state.track[job.id] = trackEntry(job));
                  saveState();
                }),
            },
            entry
              ? wording('Fighting. Let go', 'Mine. Tap to let go')
              : wording('Fight it', 'I want this one'),
          ),
      nextButton(),
    ),
  ];
};
