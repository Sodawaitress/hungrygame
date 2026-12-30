const FLAGS = {
  visa: ['Visa sponsorship mentioned', 0],
  noexp: ['No experience required', 0],
  skill: ['Asks for skills or experience', 0],
  nationality: ['Citizenship rules', 1],
  us: ['US citizenship required', 1],
  residents: ['NZ citizens and residents only', 1],
  rights: ['Needs the right to work in NZ', 0],
  whv: ['Asks for a Working Holiday Visa', 1],
  nosponsor: ['No visa sponsorship', 1],
  nzbased: ['Must live in New Zealand', 0],
  ask: ['Check who can apply', 0],
  unpaid: ['Unpaid', 0],
  lowpay: ['Pay starts below the minimum wage', 1],
};

const jobTags = (job, onJobPage) =>
  el(
    'div',
    { className: 'tags' },
    GAME_ON && levelTag(job),
    daysLeft(job) !== null &&
      daysLeft(job) <= 14 &&
      el('span', { className: 'tag hot' }, closesText(daysLeft(job))),
    job.again && el('span', { className: 'tag' }, 'Posted again'),
    isStale(job) && el('span', { className: 'tag' }, `Open ${daysSince(job.posted)} days`),
    isFresh(job) && el('span', { className: 'tag' }, job.c.scout ? 'Newly listed here' : 'New'),
    job.level === 'entry' && el('span', { className: 'tag' }, 'Entry level'),
    job.flags
      .filter((flag) => onJobPage || flag !== 'nationality')
      .map((flag) =>
        el('span', { className: 'tag' + (FLAGS[flag][1] ? ' hot' : '') }, FLAGS[flag][0]),
      ),
  );

const jobRow = (job) =>
  el(
    'li',
    {},
    el(
      'button',
      { className: 'row', onclick: () => goTo({ p: 'role', r: job.id, from: view }) },
      job.en,
      ' ',
      plateIcons(job),
      el(
        'small',
        {},
        job.hook ||
          (job.deadline
            ? `Closes ${shortDate(job.deadline)}`
            : [job.cat, job.posted && 'posted ' + howLongAgo(job.posted)]
                .filter(Boolean)
                .join(' · ')),
      ),
      skillsMatched(job) > 0 &&
        el('small', {}, `I have ${skillsMatched(job)} of ${job.want.length}`),
      GAME_ON && el('small', {}, payText(job)),
      jobTags(job),
    ),
  );

const lastSeenText = (company) =>
  company.eye
    ? `Seen on ${shortDate(company.eye)}. Nobody can check it again from here. I open the ad before I apply.`
    : company.failed || daysSince(company.checked) > 0
      ? `Last confirmed open ${shortDate(company.checked)}.`
      : 'Open today. Checked.';

const companyPage = () => {
  const company = DATA.companies.find((company) => company.id === view.c),
    jobs = JOBS.filter((job) => job.c.id === company.id),
    main = jobs.filter((job) => !job.auto),
    weight = (job) =>
      (mode !== 'combo' && fitsMode(job) ? 20 : 0) +
      (daysLeft(job) !== null && daysLeft(job) <= 14 ? 6 : 0) -
      (isStale(job) ? 3 : 0) +
      (isFresh(job) ? 4 : 0) +
      (job.flags.includes('visa') ? 3 : 0) +
      (job.flags.includes('noexp') ? 3 : 0) +
      (job.level === 'entry' ? 2 : 0) -
      (job.level === 'senior' ? 1 : 0) +
      Math.min(skillsMatched(job), 3) -
      (job.flags.includes('us') ? 9 : 0),
    more = jobs
      .filter((job) => job.auto)
      .sort((one, other) => weight(other) - weight(one) || (other.posted > one.posted ? 1 : -1)),
    shown = view.all ? more.length : 8;
  return [
    backButton(PLATES[mode] || 'Combo', { p: 'deck' }, mode),
    state.heart.includes(company.id) &&
      reasonPicker(company.id, wording('I fight this one. Why?', 'I step forward. Why this one?')),
    el(
      'div',
      { className: 'split stack' },
      el(
        'article',
        { className: 'card' },
        GAME_ON
          ? monsterCard(
              company,
              jobs
                .filter((job) => state.track[job.id])
                .sort((one, other) => state.track[other.id].stage - state.track[one.id].stage)[0] ||
                bestJob(company) ||
                jobs[0],
            )
          : scenePicture(company.scene),
        el(
          'div',
          { className: 'in' },
          el('h2', {}, company.name),
          company.line && el('p', {}, company.line),
          !company.line && whoTheyAre(company),
          company.warn && el('p', { className: 'warn' }, company.warn),
          el(
            'p',
            { className: 'links' },
            company.site
              ? externalLink('Company website', company.site)
              : externalLink('Original ad', company.roles[0].url),
            company.src && externalLink('Careers page', company.src),
          ),
          company.about.length > 0 && [
            el('h3', {}, 'What they don’t say first'),
            el(
              'ul',
              {},
              company.about.map((text) => el('li', {}, text)),
            ),
          ],
          company.people.length > 0 && [
            el('h3', {}, 'How far people get'),
            el(
              'ul',
              {},
              company.people.map((text) => el('li', {}, text)),
            ),
          ],
          !company.scout &&
            el('p', { className: 'meta', style: 'margin-top:16px' }, lastSeenText(company)),
          company.inz &&
            el(
              'p',
              { className: 'meta' },
              `${company.inz} was on the Immigration New Zealand accredited employer list on ${shortDate(DATA.inz)}. Lists change. I check again before I apply.`,
            ),
        ),
      ),
      el(
        'article',
        { className: 'panel in' },
        main.length > 0 && [
          el('h2', {}, 'What’s inside'),
          el('ul', { className: 'rows' }, main.map(jobRow)),
        ],
        more.length > 0 && [
          el(
            'h2',
            { style: main.length ? 'margin-top:28px' : '' },
            main.length ? 'Other open jobs' : 'Open jobs',
          ),
          el('ul', { className: 'rows' }, more.slice(0, shown).map(jobRow)),
          more.length > shown &&
            el(
              'button',
              {
                id: 'more',
                className: 'more',
                onclick: () => {
                  view = { ...view, all: 1 };
                  const scroll = scrollY;
                  render();
                  scrollTo(0, scroll);
                },
              },
              `${more.length - shown} more`,
            ),
        ],
      ),
    ),
    el(
      'div',
      { className: 'bar two-up' },
      superLikeButton('super', bestJob(company) || jobs[0]),
      nextButton(),
    ),
  ];
};

const whoTheyAre = (company) =>
  company.us
    ? el('blockquote', {}, company.us)
    : el(
        'p',
        { className: 'links' },
        'The ad does not say who they are. ',
        externalLink(
          'I look them up',
          company.site ||
            'https://duckduckgo.com/?q=' + encodeURIComponent(company.name + ' New Zealand'),
        ),
      );
