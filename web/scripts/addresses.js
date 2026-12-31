/* every page has its own address, so I can go back, keep it, or open five at once */

/* the name in the address, and which parts of the view follow it */
const ADDRESSES = {
  home: [''],
  deck: ['deck'],
  co: ['company', 'c'],
  role: ['job', 'r'],
  week: ['arena'],
  chase: ['case', 'r', 'at'],
  paper: ['paper', 'r', 'n'],
  me: ['tribute'],
  dig: ['dig', 's', 'q'],
  intro: ['meet-me', 'at'],
  ask: ['tell', 'n'],
  card: ['scar', 'k'],
  write: ['write', 'r', 'n'],
  build: ['build', 'b'],
  market: ['districts'],
  out: ['outside'],
};

const addressOf = (page) => {
  const [name, ...parts] = ADDRESSES[page.p],
    values = parts.map((part) => page[part]);
  while (values.length && values.at(-1) == null) values.pop();
  return '#/' + [name, ...values.map((value) => encodeURIComponent(value ?? ''))].join('/');
};

const pageAt = (address) => {
  try {
    const [name, ...values] = address.replace(/^#\/?/, '').split('/').map(decodeURIComponent),
      found = Object.entries(ADDRESSES).find(([, [other]]) => other === name);
    if (!found) return { p: 'home' };
    const [p, [, ...parts]] = found,
      page = { p };
    parts.forEach((part, index) => {
      if (values[index]) page[part] = part === 'q' ? Number(values[index]) || 0 : values[index];
    });
    return page;
  } catch {
    return { p: 'home' };
  }
};

/* an old address can name a company or a project that has left the list; some pages live only on my computer */
const stillHere = (page) =>
  (HAS_DATABASE || !['paper', 'dig', 'intro', 'out'].includes(page.p)) &&
  (page.p !== 'co' || DATA.companies.some((company) => company.id === page.c)) &&
  (page.p !== 'build' || DATA.projects.some((project) => project.id === page.b));

const pageTitle = () => {
  const job = view.r && JOBS.find((job) => job.id === view.r),
    company = view.c && DATA.companies.find((company) => company.id === view.c),
    name = job ? `${job.en}, ${job.c.name}` : company ? company.name : PAGE_NAMES[view.p];
  return name && view.p !== 'home' ? `${name} · Hunger Game` : 'Hunger Game';
};

/* what I was looking at stays with its address; a half-pressed delete does not */
const rememberPlace = () => {
  const { del, stop, ...place } = view;
  history.replaceState({ view: place, scroll: scrollY }, '', location.hash || '#/');
};

const showAddress = (newView) => {
  const address = addressOf(newView),
    isSame = address === (location.hash || '#/');
  history[isSame ? 'replaceState' : 'pushState']({ view: newView, scroll: 0 }, '', address);
};

const openAddress = (saved) => {
  const page = saved?.view || pageAt(location.hash);
  view = stillHere(page) ? page : { p: 'home' };
  if (view !== page) history.replaceState(null, '', '#/');
  skillNote = message = '';
  render();
  scrollTo(0, saved?.scroll || 0);
};

/* a way to another page that also opens in a new tab */
const pageLink = (target, props, ...children) =>
  el(
    'a',
    {
      ...props,
      draggable: false,
      href: addressOf(target),
      onclick: (event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey) return;
        event.preventDefault();
        goTo(target);
      },
    },
    ...children,
  );
