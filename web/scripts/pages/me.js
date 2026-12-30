/* six months to level up in. The list is the gear I do not carry, by how many open monsters wear it */
const trainingPanel = () => {
  const gear = {};
  for (const job of JOBS)
    if (job.c.scout ? isOpen(job) : daysSince(job.c.checked) <= 7)
      for (const skill of job.want)
        if (!iHave(skill)) {
          const entry = (gear[skill] ??= { x: skill, n: 0, top: 0 });
          entry.n++;
          entry.top = Math.max(entry.top, levelOf(job));
        }
  const top = Object.values(gear)
      .sort((one, other) => other.n - one.n || other.top - one.top)
      .slice(0, 3),
    endDate =
      state.train &&
      (() => {
        const date = new Date(state.train + 'T12:00Z'),
          dayOfMonth = date.getUTCDate();
        date.setUTCMonth(date.getUTCMonth() + 6);
        if (date.getUTCDate() !== dayOfMonth) date.setUTCDate(0);
        return date.toISOString().slice(0, 10);
      })(),
    totalDays = endDate && daysSince(state.train) - daysSince(endDate),
    dayNumber = endDate && Math.min(totalDays, daysSince(state.train) + 1);
  return el(
    'article',
    { className: 'panel in' },
    el('h2', {}, 'Six months to level up'),
    endDate
      ? [
          el(
            'p',
            {},
            daysSince(endDate) >= 0
              ? 'Six months are over. I go back in.'
              : `Day ${dayNumber} of ${totalDays}. It ends on ${shortDate(endDate)}.`,
          ),
          el(
            'div',
            { className: 'xp' },
            el('i', { style: `width:${(100 * dayNumber) / totalDays}%` }),
          ),
        ]
      : el(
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
        ),
    top.length > 0 && [
      el('h3', {}, 'Gear to train for'),
      el(
        'ul',
        { style: 'padding:0;margin:0' },
        top.map(({ x: skill, n: count, top: highest }) => {
          const project = DATA.projects.find((project) => project.tag === skill);
          return el(
            'li',
            { className: 'need' },
            el('p', { className: 'name' }, DATA.have[skill]),
            el(
              'p',
              { className: 'meta' },
              `${countOf(count, 'monster')} ${count === 1 ? 'wears' : 'wear'} it${highest ? `, up to Lv ${highest}` : ''}`,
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
        }),
      ),
    ],
    endDate &&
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
      ),
  );
};

const mePage = () => {
  const tracked = JOBS.filter((job) => state.track[job.id] && job.kind),
    closeJobs = JOBS.filter(
      (job) =>
        skillsMatched(job) &&
        (job.c.scout ? isOpen(job) : daysSince(job.c.checked) <= 7) &&
        (!job.auto || job.want.length > 2) &&
        !job.flags.includes('us'),
    )
      .sort(
        (one, other) =>
          skillsMatched(other) / other.want.length - skillsMatched(one) / one.want.length ||
          skillsMatched(other) - skillsMatched(one),
      )
      .slice(0, 5),
    kindCounts = {};
  for (const job of tracked)
    for (const kind of job.kind) kindCounts[kind] = (kindCounts[kind] || 0) + 1;
  const commonKinds = Object.entries(kindCounts)
    .sort((one, other) => other[1] - one[1])
    .filter((entry, index, one) => entry[1] === one[0][1] && entry[1] > 1)
    .map((entry) => DATA.kind[entry[0]]);
  const missing = {};
  for (const job of closeJobs)
    for (const skill of job.want) if (!iHave(skill)) missing[skill] = (missing[skill] || 0) + 1;
  const mostMissing = Object.entries(missing).sort((one, other) => other[1] - one[1])[0];
  const likedOnes = DATA.companies.filter((company) => state.heart.includes(company.id)),
    startedProjects = DATA.projects.filter(stepsDone),
    panel = (...children) => el('article', { className: 'panel in' }, children);
  return [
    HAS_DATABASE &&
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
      ),
    el(
      'div',
      { className: 'split stack' },
      el(
        'div',
        { className: 'stack' },
        mentorPanel(),
        scarList(),
        panel(
          el(
            'h2',
            {},
            state.have.length ? `What I carry: ${state.have.length}` : 'I come in with nothing',
          ),
          state.have.length
            ? el(
                'div',
                { className: 'chips' },
                state.have.map((skill) =>
                  el(
                    'button',
                    {
                      'aria-pressed': 'true',
                      'aria-label': 'Remove ' + DATA.have[skill],
                      onclick: () => {
                        toggleInList('have', skill);
                        const scroll = scrollY;
                        render();
                        scrollTo(0, scroll);
                      },
                    },
                    DATA.have[skill] + ' ×',
                  ),
                ),
              )
            : el(
                'p',
                {},
                'I look around. A job wants something I have. I tap it, and I carry it from then on.',
              ),
        ),
      ),
      el(
        'div',
        { className: 'stack' },
        GAME_ON && trainingPanel(),
        startedProjects.length > 0 &&
          panel(
            el('h2', {}, 'What I am making'),
            el(
              'ul',
              { className: 'rows' },
              startedProjects.map((project) =>
                el(
                  'li',
                  {},
                  el(
                    'button',
                    {
                      className: 'row',
                      onclick: () => goTo({ p: 'build', b: project.id, from: { p: 'me' } }),
                    },
                    project.title,
                    el('small', {}, `${stepsDone(project)} of ${project.steps.length} steps done`),
                  ),
                ),
              ),
            ),
          ),
        closeJobs.length > 0 &&
          panel(
            el('h2', {}, 'Close enough to hit'),
            el(
              'ul',
              { className: 'rows' },
              closeJobs.map((job) => {
                const lacking = job.want.filter((skill) => !iHave(skill));
                return el(
                  'li',
                  {},
                  el(
                    'button',
                    {
                      className: 'row',
                      onclick: () => goTo({ p: 'role', r: job.id, from: { p: 'me' } }),
                    },
                    `${job.en} · ${job.c.name}`,
                    el(
                      'small',
                      {},
                      lacking.length
                        ? `I have ${skillsMatched(job)}. Missing: ${lacking.map((skill) => DATA.have[skill]).join(', ')}`
                        : 'I have everything they list',
                    ),
                    job.c.warn && el('small', {}, 'They check citizenship'),
                  ),
                );
              }),
            ),
            mostMissing &&
              mostMissing[1] > 1 && [
                el('h3', {}, 'What I lack'),
                el(
                  'p',
                  {},
                  `${mostMissing[1]} of these want the same thing. I don’t have it: ${DATA.have[mostMissing[0]]}.`,
                ),
              ],
          ),
        tracked.length > 0 &&
          panel(
            el('h2', {}, 'What I go after'),
            el(
              'p',
              {},
              commonKinds.length
                ? `They have this in common: ${commonKinds.join(', ')}.`
                : 'Too few to see a trail. I need more.',
            ),
            commonKinds.length > 0 &&
              el('p', { className: 'meta' }, 'Counted from the jobs I chose. Nothing else.'),
          ),
        likedOnes.length > 0 &&
          panel(
            el('h2', {}, wording('What I picked a fight with', 'Where I stepped forward')),
            el(
              'ul',
              { className: 'rows' },
              likedOnes.map((company) =>
                el(
                  'li',
                  {},
                  el(
                    'button',
                    { className: 'row', onclick: () => goTo({ p: 'co', c: company.id }) },
                    company.name,
                    el('small', {}, company.hook),
                  ),
                ),
              ),
            ),
          ),
        panel(
          el(
            'p',
            {},
            HAS_DATABASE
              ? 'Kept in the database on this computer.'
              : canStore
                ? 'Kept in this browser, on this device. Nowhere else.'
                : 'Nothing can be kept here. I close the page and it is gone.',
          ),
          el(
            'div',
            { className: 'go' },
            el('button', { id: 'out', onclick: downloadCopy }, 'Save a copy'),
            el('button', { id: 'in', onclick: uploadCopy }, 'Load a copy'),
          ),
          el('p', { className: 'gain', role: 'status' }, message),
        ),
      ),
    ),
  ];
};
