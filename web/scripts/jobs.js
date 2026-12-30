const STAGES = [
  'Hunting',
  'Sharpening',
  'In the arena',
  'Silver parachute',
  'Interview',
  'Victor',
  'Fallen',
];

const isFresh = (job) =>
  (job.posted && daysSince(job.posted) <= 7) || (job.seen && daysSince(job.seen) <= 3);

const trackEntry = (job) => ({
  t: job.en,
  co: job.c.name,
  url: job.url,
  at: TODAY,
  stage: 0,
  since: TODAY,
});

const isOpen = (job) => !job.closes || job.closes >= TODAY;

/* a job I bring in myself: it has a name, a company and a link, and it is fought like any other */
const addOwnJob = (id, entry) => {
  const company = {
      id: 'u-' + id.slice(2),
      name: entry.co,
      place: '',
      scene: 'town',
      scout: true,
      hook: entry.t,
      line: '',
      about: [],
      people: [],
      site: '',
      checked: TODAY,
      failed: false,
    },
    job = {
      id,
      en: entry.t,
      url: entry.url,
      c: company,
      posted: '',
      seen: '',
      pay: '',
      deadline: '',
      closes: '',
      flags: [],
      level: '',
      cat: '',
      where: [],
      want: [],
      auto: true,
      eye: entry.at,
      eat: [],
    };
  company.roles = [job];
  JOBS.push(job);
};

for (const [id, t] of Object.entries(state.track)) if (id.startsWith('u:')) addOwnJob(id, t);

/* older saved likes used list positions; move them to the ad's own id */
for (const o of state.like) {
  const job = JOBS.find((job) => job.id === (DATA.legacy[o] || o));
  if (job && !state.track[job.id]) state.track[job.id] = trackEntry(job);
}

state.like = [];

/* a company nobody could confirm for a week is not recommended */
const activeCompanies = DATA.companies.filter((company) =>
  company.scout ? company.roles.some(isOpen) : daysSince(company.checked) <= 7,
);

/* full companies and one-ad employers take turns, so the first minutes are never all of one kind */
const alternate = (companies) => {
  const full = companies.filter((company) => !company.scout),
    small = companies.filter((company) => company.scout),
    mixed = [];
  while (full.length || small.length) {
    if (full.length) mixed.push(full.shift());
    if (small.length) mixed.push(small.shift());
  }
  return mixed;
};

const iHave = (skill) => state.have.includes(skill);

const skillsMatched = (job) => job.want.filter(iHave).length;

const PLATES = { chips: 'Chips', chicken: 'Chicken', cake: 'Cake', champignon: 'Champignon' };

const platesOf = (job) => state.eat[job.id] || job.eat;

const fitsMode = (job) => mode === 'combo' || platesOf(job).includes(mode);

let mode = 'combo';

/* Empty profile: every company, mixed. With a profile: closest first, every third one deliberately not close. Nothing is ever hidden. */
/* like a shelf: what goes off soonest is in front, then what just came in; ads that have hung for 90 days or cannot be confirmed go to the back */
const daysLeft = (job) => (job.deadline && job.deadline >= TODAY ? -daysSince(job.deadline) : null);

const isStale = (job) => job.posted && daysSince(job.posted) > 90;

const urgency = (job) =>
  daysLeft(job) !== null && daysLeft(job) <= 14
    ? 0
    : isFresh(job)
      ? 1
      : isStale(job) || job.eye
        ? 3
        : 2;

const bestJob = (company) =>
  [...company.roles]
    .filter((job) => isOpen(job) && fitsMode(job))
    .sort(
      (one, other) =>
        urgency(one) - urgency(other) || (daysLeft(one) ?? 99) - (daysLeft(other) ?? 99),
    )[0];

const closesText = (days) =>
  days === 0 ? 'Closes today' : days === 1 ? 'Closes tomorrow' : `Closes in ${days} days`;

const companyQueue = (wantedMode = mode) => {
  const companies = unseenCompanies(wantedMode),
    modeBefore = mode;
  mode = wantedMode;
  const sortKeys = new Map(
    companies.map((company) => {
      const job = bestJob(company);
      return [company, [urgency(job), urgency(job) === 0 ? daysLeft(job) : 0]];
    }),
  );
  mode = modeBefore;
  return companies.sort(
    (one, other) =>
      sortKeys.get(one)[0] - sortKeys.get(other)[0] ||
      sortKeys.get(one)[1] - sortKeys.get(other)[1],
  );
};

const unseenCompanies = (wantedMode) => {
  const modeBefore = mode;
  mode = wantedMode;
  const companies = activeCompanies.filter(
    (company) =>
      !state.pass.includes(company.id) &&
      !state.heart.includes(company.id) &&
      company.roles.some((job) => isOpen(job) && fitsMode(job)),
  );
  mode = modeBefore;
  if (!state.have.length) return alternate(companies);
  const matchShare = (company) =>
      Math.max(
        ...company.roles
          .filter((job) => job.want.length > 2)
          .map((job) => skillsMatched(job) / job.want.length),
        0,
      ),
    byMatch = alternate(companies).sort((one, other) => matchShare(other) - matchShare(one)),
    mixed = [];
  while (byMatch.length) mixed.push(mixed.length % 3 === 2 ? byMatch.pop() : byMatch.shift());
  return mixed;
};
