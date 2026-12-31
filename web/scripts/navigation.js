let view = { p: 'home' };

let skillNote = '';

let message = '';

const goTo = (newView) => {
  rememberPlace();
  showAddress(newView);
  view = newView;
  skillNote = message = '';
  render();
  const main = $('m');
  main.classList.remove('in-view');
  void main.offsetWidth;
  main.classList.add('in-view');
  scrollTo(0, 0);
  const heading = $('m').querySelector('h2');
  if (heading) {
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
  }
};

const externalLink = (text, url) =>
  el('a', { draggable: false, href: url, target: '_blank', rel: 'noopener' }, text);

const backButton = (text, target, plate) =>
  el(
    'button',
    { className: 'back', onclick: () => goTo(target) },
    '‹ ',
    plate && plate !== 'combo' && plateIcon(plate),
    text,
  );

const nextButton = () => {
  const company = companyQueue()[0];
  return el(
    'button',
    { id: 'next', className: 'next', onclick: () => goTo(company ? { p: 'deck' } : { p: 'home' }) },
    company ? 'Next ›' : 'I go back ›',
  );
};

const nextBar = () => el('div', { className: 'bar' }, nextButton());

const PAGE_NAMES = {
  chase: 'My case',
  home: 'Cornucopia',
  me: 'Tribute',
  week: 'Arena',
  card: 'My scar',
  out: 'Out there',
};

const updateAndFocus = (id, change) => {
  change();
  const scroll = scrollY;
  render();
  lastHit = '';
  scrollTo(0, scroll);
  $(id)?.focus({ preventScroll: true });
};

/* words typed but not yet handed in stay while the page is open */
const typedText = {};

const textArea = (id, label, max, start = '') =>
  el('textarea', {
    id,
    'aria-label': label,
    maxLength: max,
    lang: 'en-NZ',
    spellcheck: true,
    value: typedText[id] ?? start,
    oninput: (event) => {
      typedText[id] = event.target.value;
    },
  });

const enableWhenFilled = (field, button) => {
  const update = () => {
    button.disabled = !field.value.trim();
  };
  field.addEventListener('input', update);
  update();
  return button;
};

const backLabel = (from) =>
  from?.p === 'role'
    ? JOBS.find((job) => job.id === from.r)?.en || 'Job'
    : PAGE_NAMES[from?.p] || 'Tribute';

/* copies the text; where the browser does not allow it, the text is selected and I press copy myself */
const copyTextButton = (props, label, text, findOnPage) => {
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = 'Copied';
    } catch {
      const selection = getSelection(),
        range = document.createRange();
      range.selectNodeContents(findOnPage());
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = 'Press copy';
    }
  };
  const button = el('button', { ...props, onclick: copy }, label);
  return button;
};
