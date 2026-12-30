/* a super like: this one gets everything. Straight to the page where I make my case */
const superLike = (chosen) => {
  const job = JOBS.find((job) => job.id === chosen.id);
  if (!state.heart.includes(job.c.id)) state.heart = [...state.heart, job.c.id];
  state.pass = state.pass.filter((chosen) => chosen !== job.c.id);
  state.track[job.id] = { ...(state.track[job.id] || trackEntry(job)), super: true };
  saveState();
  goTo({ p: 'chase', r: job.id, from: { p: 'week' } });
};

const superLikeButton = (id, job) =>
  el(
    'button',
    { id, className: 'star', onclick: () => superLike(job) },
    icon('star'),
    'Super like',
  );

/* the reasons you can tap come from the job itself; tapping none means nothing is assumed */
const LINES_OF_WORK = {
  drone: 'Maps and drones',
  bird: 'Animals and nature',
  rock: 'Science',
  kids: 'Teaching',
  dress: 'Design',
  museum: 'Museums and art',
  stage: 'Theatre and events',
  plant: 'Plants and outdoors',
  chart: 'Data and software',
};

const reasonsFor = (company) => {
  const job = bestJob(company) || company.roles[0],
    lineOfWork = LINES_OF_WORK[company.scene] || (job.cat !== 'Other' && job.cat);
  return [
    lineOfWork && ['work', lineOfWork],
    job.where[0] && ['place', job.where[0]],
    job.pay && ['pay', 'The pay'],
    /part.?time|casual|h\/week|FTE/i.test(job.en) && ['hours', 'Part time'],
    job.flags.includes('noexp') && ['level', 'No experience needed'],
    job.flags.includes('skill') && ['level', 'Asks for experience'],
    job.level === 'senior' && ['level', 'Senior level'],
    company.roles.length === 1 && ['title', 'This job title'],
    ['company', 'The company'],
    ['none', 'Can’t say'],
  ].filter(Boolean);
};

const reasonPicker = (id, ask) => {
  if (!id) return null;
  const company = DATA.companies.find((company) => company.id === id);
  if (!company) return null;
  const chosen = state.why[id] || [];
  return el(
    'div',
    { className: 'why' },
    el('p', { className: 'name' }, ask),
    el(
      'div',
      { className: 'chips' },
      reasonsFor(company).map(([kind, text], index) => {
        const reason = kind + ':' + text;
        return el(
          'button',
          {
            id: 'y' + index,
            'aria-pressed': String(chosen.includes(reason)),
            onclick: () => {
              const reasons = chosen.includes(reason)
                ? chosen.filter((other) => other !== reason)
                : [...chosen, reason];
              if (reasons.length) state.why[id] = reasons;
              else delete state.why[id];
              saveState();
              const scroll = scrollY;
              render();
              scrollTo(0, scroll);
              $('y' + index).focus({ preventScroll: true });
            },
          },
          text,
        );
      }),
    ),
  );
};

/* one pile, no rounds. What closes soon comes first, then what is new, then what I had not got to. A company I liked comes back between the others, and I say if I go deep.
   Just liked or put aside: it returns after a week, or the next day when an ad is about to close */
let cardsSinceLiked = 0;

const likedCompanies = (wantedMode = mode) => {
  const modeBefore = mode;
  mode = wantedMode;
  const companies = activeCompanies
    .filter(
      (company) =>
        state.heart.includes(company.id) &&
        company.roles.some((job) => isOpen(job) && fitsMode(job)) &&
        !company.roles.some((job) => state.track[job.id]),
    )
    .filter((company) => {
      const putAside = state.later[company.id],
        left = daysLeft(bestJob(company));
      return !putAside || daysSince(putAside) >= (left !== null && left <= 14 ? 1 : 7);
    })
    .map((company) => [company, bestJob(company)])
    .sort(
      (one, other) =>
        urgency(one[1]) - urgency(other[1]) ||
        (daysLeft(one[1]) ?? 99) - (daysLeft(other[1]) ?? 99) ||
        (state.later[one[0].id] ? 1 : 0) - (state.later[other[0].id] ? 1 : 0),
    )
    .map((pair) => pair[0]);
  mode = modeBefore;
  return companies;
};
