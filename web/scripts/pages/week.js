/* the week starts on Monday; a plan is days, a place and the jobs you will send */
const mondayOf = (date) => {
  const day = new Date(date + 'T12:00Z');
  day.setUTCDate(day.getUTCDate() - ((day.getUTCDay() + 6) % 7));
  return day.toISOString().slice(0, 10);
};

const THIS_WEEK = mondayOf(TODAY);

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

const TODAY_NAME = WEEKDAYS[(new Date(TODAY + 'T12:00Z').getUTCDay() + 6) % 7];

const QUIET_DAYS = 21;

const isQuiet = (entry) => entry.stage === 2 && daysSince(entry.since) >= QUIET_DAYS;

const isJobOpen = (id) => {
  const job = JOBS.find((job) => job.id === id);
  return job && isOpen(job);
};

const planOf = (week) => ({ days: [], place: '', jobs: [], ...state.plan[week] });

const setPlan = (changes) => {
  state.plan = { ...state.plan, [THIS_WEEK]: { ...planOf(THIS_WEEK), ...changes } };
  saveState();
};

const isSent = (id) => (state.track[id]?.stage || 0) >= 2;

const setStage = (id, stage) => {
  lastHit = (stage === 5 ? '$' : '!') + id;
  state.track[id] = { ...state.track[id], stage: stage, since: TODAY };
  saveState();
};

const weekPlan = () => {
  const plan = planOf(THIS_WEEK),
    sendable = Object.entries(state.track).filter(
      ([id, entry]) => plan.jobs.includes(id) || (entry.stage < 2 && isJobOpen(id)),
    ),
    lastWeek = Object.keys(state.plan)
      .filter((week) => week < THIS_WEEK && state.plan[week].jobs?.length)
      .sort()
      .pop(),
    lastJobs = lastWeek && state.plan[lastWeek].jobs,
    toggle = (key, value) =>
      setPlan({
        [key]: plan[key].includes(value)
          ? plan[key].filter((other) => other !== value)
          : [...plan[key], value],
      }),
    dateOf = (index) => {
      const day = new Date(THIS_WEEK + 'T12:00Z');
      day.setUTCDate(day.getUTCDate() + index);
      return day.getUTCDate();
    };
  return el(
    'article',
    { className: 'panel in' },
    el('h2', {}, 'This week'),
    lastJobs &&
      el(
        'p',
        { className: 'meta' },
        `Week of ${shortDate(lastWeek)}. I said ${lastJobs.length}. I sent ${lastJobs.filter(isSent).length}.`,
      ),
    el('h3', {}, 'The days I fight'),
    el(
      'div',
      { className: 'days' },
      WEEKDAYS.map((name, index) =>
        el(
          'button',
          {
            id: 'd-' + name,
            className: name === TODAY_NAME ? 'now' : '',
            'aria-pressed': String(plan.days.includes(name)),
            onclick: () => updateAndFocus('d-' + name, () => toggle('days', name)),
          },
          name,
          el('b', {}, dateOf(index)),
        ),
      ),
    ),
    el('h3', {}, el('label', { htmlFor: 'where' }, 'Where I stand my ground')),
    el('input', {
      id: 'where',
      className: 'field',
      value: plan.place,
      maxLength: 60,
      onchange: (event) => setPlan({ place: event.target.value.trim() }),
    }),
    el('h3', {}, 'What I send in'),
    sendable.length
      ? el(
          'ul',
          { className: 'rows' },
          sendable.map(([id, entry]) => {
            const isPlanned = plan.jobs.includes(id);
            return el(
              'li',
              { className: 'send' },
              el(
                'button',
                {
                  id: 'p-' + id,
                  className: 'pick',
                  'aria-pressed': String(isPlanned),
                  onclick: () => updateAndFocus('p-' + id, () => toggle('jobs', id)),
                },
                entry.t,
                el('small', {}, entry.co),
              ),
              isPlanned &&
                (isSent(id)
                  ? el('span', { className: 'tag' }, 'Sent')
                  : el(
                      'button',
                      {
                        id: 's-' + id,
                        onclick: () => updateAndFocus('p-' + id, () => setStage(id, 2)),
                      },
                      'I sent it',
                    )),
            );
          }),
        )
      : [
          el('p', {}, 'Nothing to send. I need a job to go after.'),
          el('button', { onclick: () => goTo({ p: 'home' }) }, 'Cornucopia'),
        ],
  );
};

const deadlineOrder = ([id, entry]) => {
  const job = JOBS.find((job) => job.id === id);
  return entry.stage < 2 && job ? (daysLeft(job) ?? 999) : 999;
};

const weekPage = () => {
  const entries = Object.entries(state.track).sort(
    (one, other) =>
      !!other[1].super - !!one[1].super ||
      deadlineOrder(one) - deadlineOrder(other) ||
      other[1].stage - one[1].stage ||
      (other[1].at > one[1].at ? 1 : -1),
  );
  return [
    el(
      'div',
      { className: 'split stack' },
      weekPlan(),
      entries.length > 0 &&
        el(
          'article',
          { className: 'panel in' },
          el(
            'h2',
            {},
            entries.length === 1
              ? wording('One monster. I keep it in sight', 'One job. I keep it in sight')
              : `${entries.length} ${wording('monsters', 'jobs')}. I keep them in sight`,
          ),
          entries.map(trackedJob),
        ),
    ),
  ];
};

const whatComesNext = (id, entry) => {
  const others = Object.entries(state.track).filter(
      ([otherId, other]) =>
        otherId !== id && ((other.stage < 2 && isJobOpen(otherId)) || otherId === entry.then),
    ),
    nextEntry = state.track[entry.then];
  if (isQuiet(entry))
    return el(
      'p',
      { className: 'warn' },
      `${daysSince(entry.since)} days. No reply. The cannon fires. `,
      nextEntry &&
        nextEntry.stage < 2 &&
        el(
          'button',
          {
            className: 'more',
            onclick: () => goTo({ p: 'role', r: entry.then, from: { p: 'week' } }),
          },
          `Next: ${nextEntry.t} ›`,
        ),
    );
  return (
    entry.stage === 2 &&
    others.length > 0 &&
    el(
      'p',
      { className: 'then' },
      el('label', { htmlFor: 'n-' + id }, 'Three weeks of silence and I move on to '),
      el(
        'select',
        {
          id: 'n-' + id,
          onchange: (event) => {
            state.track[id] = { ...state.track[id], then: event.target.value };
            saveState();
          },
        },
        el('option', { value: '' }, '…'),
        others.map(([otherId, other]) =>
          el(
            'option',
            { value: otherId, selected: otherId === entry.then },
            `${other.t}, ${other.co}`,
          ),
        ),
      ),
    )
  );
};

const trackedJob = ([id, entry]) => {
  const job = JOBS.find((job) => job.id === id),
    closedOn = DATA.closed[id],
    history =
      entry.stage === 0
        ? ''
        : ' ' +
          [
            '',
            'I started writing @.',
            'I sent it in @.',
            'A silver parachute, @. They replied.',
            'They called me in @.',
            '' + wording('They said yes @. It is down.', 'They said yes @. I won this one.') + '',
            '' +
              wording(
                'They said no @. It won. I am still here.',
                'They said no @. I am still here.',
              ) +
              '',
          ][entry.stage].replace('@', howLongAgo(entry.since));
  return el(
    'div',
    { className: 'track' },
    GAME_ON &&
      job &&
      el(
        'div',
        { className: 'ring' },
        monsterCard(job.c, job),
        el('div', {}, levelTag(job), healthBar(job)),
      ),
    el('p', { className: 'name' }, entry.super && icon('star'), entry.t),
    el('p', { className: 'meta' }, entry.co),
    job &&
      entry.stage < 2 &&
      el(
        'button',
        { className: 'star', onclick: () => goTo({ p: 'chase', r: id, from: { p: 'week' } }) },
        'Make my case',
      ),
    job && isOpen(job)
      ? el(
          'p',
          {},
          (job.eye
            ? `Seen open on ${shortDate(job.eye)}. Nobody can check it again from here.`
            : daysSince(job.c.checked) > 0
              ? `Last confirmed open ${shortDate(job.c.checked)}.`
              : 'Still open today.') +
            (job.deadline ? ` Closes ${shortDate(job.deadline)}.` : '') +
            history,
        )
      : el(
          'p',
          { className: 'warn' },
          (job
            ? `Closed on ${shortDate(job.closes)}.`
            : closedOn
              ? `They took it down on ${shortDate(closedOn)}.`
              : 'Gone from the list.') + history,
        ),
    whatComesNext(id, entry),
    GAME_ON && entry.stage === 5 && workButton(id, job),
    el(
      'div',
      { className: 'foot' },
      el(
        'select',
        {
          id: 'g-' + id,
          'aria-label': 'Where are you with ' + entry.t,
          onchange: (event) => updateAndFocus('g-' + id, () => setStage(id, +event.target.value)),
        },
        STAGES.map((name, index) =>
          el('option', { value: index, selected: entry.stage === index }, name),
        ),
      ),
      job
        ? el(
            'button',
            { onclick: () => goTo({ p: 'role', r: id, from: { p: 'week' } }) },
            'Open job',
          )
        : el('span', { className: 'links' }, externalLink('Original link', entry.url)),
      el(
        'button',
        {
          'aria-label': 'Let go of ' + entry.t,
          onclick: () => {
            delete state.track[id];
            saveState();
            render();
          },
        },
        'Let go',
      ),
    ),
  );
};
