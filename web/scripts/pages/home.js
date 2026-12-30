/* any link to an ad: the same ad has many addresses, so the number counts where there is one */
const adKeyOf = (address) => {
  try {
    const url = new URL(address),
      host = url.hostname.replace(/^(www|nz)\./, '').replace(/^seek\.co\.nz$/, 'seek.com'),
      number = url.pathname.match(/\/job(?:s\/view)?\/(?:[^/]*-)?(\d{6,})/);
    return /^https?:$/.test(url.protocol)
      ? host +
          (number
            ? '#' + number[1]
            : url.pathname.replace(/\/(apply|application)?\/?$/, '') +
              (/[?&](id|jid|gh_jid|jobid)=/i.test(url.search) ? url.search : ''))
      : '';
  } catch {
    return '';
  }
};

const linkForm = () => {
  const input = el('input', {
      id: 'link',
      className: 'field',
      type: 'url',
      inputMode: 'url',
      autocomplete: 'off',
      value: typedText.link || '',
      oninput: (event) => {
        typedText.link = event.target.value;
      },
    }),
    found = view.found,
    search = () => {
      const address = input.value.trim(),
        key = adKeyOf(address);
      if (!key) {
        message = 'That is not a link.';
        return updateAndFocus('link', () => {});
      }
      const job = JOBS.find((job) => adKeyOf(job.url) === key);
      delete typedText.link;
      if (job) return goTo({ p: 'role', r: job.id, from: { p: 'home' } });
      typedText.link = address;
      view = { ...view, found: address };
      updateAndFocus('newjob', () => {});
    };
  if (found) {
    const jobField = el('input', { id: 'newjob', className: 'field', maxLength: 120 }),
      companyField = el('input', { id: 'newco', className: 'field', maxLength: 80 });
    return el(
      'article',
      { className: 'panel in', style: 'margin-top:20px' },
      el('h2', {}, 'Not on the list. Mine now.'),
      el('h3', {}, el('label', { htmlFor: 'newjob' }, 'What is the job?')),
      jobField,
      el('h3', {}, el('label', { htmlFor: 'newco' }, 'Who wants me?')),
      companyField,
      el(
        'div',
        { className: 'go' },
        el(
          'button',
          {
            className: 'main',
            onclick: () => {
              const title = jobField.value.trim(),
                company = companyField.value.trim();
              if (!title || !company) return (title ? companyField : jobField).focus();
              const id = 'u:' + hashOf(adKeyOf(found)).toString(36);
              state.track[id] = {
                t: title,
                co: company,
                url: found,
                at: TODAY,
                stage: 0,
                since: TODAY,
              };
              addOwnJob(id, state.track[id]);
              delete typedText.link;
              saveState();
              goTo({ p: 'role', r: id, from: { p: 'home' }, paste: 1 });
            },
          },
          wording('Fight it', 'I want this one'),
        ),
        el(
          'button',
          {
            onclick: () => {
              delete typedText.link;
              goTo({ p: 'home' });
            },
          },
          'Leave it',
        ),
      ),
    );
  }
  return el(
    'form',
    {
      className: 'panel in',
      style: 'margin-top:20px',
      onsubmit: (event) => {
        event.preventDefault();
        search();
      },
    },
    el('h3', { style: 'margin-top:0' }, el('label', { htmlFor: 'link' }, 'I have a link')),
    input,
    el('div', { className: 'go' }, el('button', { className: 'main', id: 'find' }, 'Go')),
    el('p', { className: 'gain', role: 'status' }, message),
  );
};

const homePage = () => [
  todayBanner(),
  el(
    'h2',
    { className: 'ask' },
    wording('Starving? Go hunt. Fast, slave.', 'Starving? Go hunt. Fast, tribute.'),
  ),
  el(
    'div',
    { className: 'menu' },
    [...Object.entries(PLATES), ['combo', 'Combo']].map(([plate, name]) => {
      return el(
        'button',
        {
          id: 'm-' + plate,
          className: plate + '-c',
          onclick: () => {
            mode = plate;
            goTo({ p: 'deck' });
          },
        },
        plate === 'combo'
          ? foodPicture(
              plate,
              '0 0 360 190',
              ['chips', 'chicken', 'cake', 'champignon']
                .map(
                  (food, index) =>
                    `<use href="#f-${food}" x="${[-6, 82, 172, 254][index]}" y="${[70, 64, 72, 76][index]}" width="${[112, 124, 116, 126][index]}" height="${[112, 124, 116, 126][index]}"/>`,
                )
                .join(''),
            )
          : foodPicture(
              plate,
              {
                chips: '6 -58 176 228',
                chicken: '2 -40 172 223',
                cake: '-6 -60 174 225',
                champignon: '20 -62 164 212',
              }[plate],
            ),
        plate === 'combo' &&
          el(
            'span',
            { className: 'wide' },
            foodPicture(
              plate,
              '0 0 640 200',
              [
                ['chips', 0, 10, 190],
                ['chicken', 160, 24, 176],
                ['cake', 318, 16, 184],
                ['champignon', 478, 20, 180],
              ]
                .map(
                  ([food, x, y, width]) =>
                    `<use href="#f-${food}" x="${x}" y="${y}" width="${width}" height="${width}"/>`,
                )
                .join(''),
            ),
          ),
        el(
          'span',
          { className: 't' },
          name,
          el('small', {}, countText(plate)),
          DATA.low.includes(plate) && el('small', {}, 'Not many left. It won’t last.'),
        ),
      );
    }),
  ),
  linkForm(),
];

const hasNewJob = (company, wantedMode = mode) => {
  const modeBefore = mode;
  mode = wantedMode;
  const found = company.roles.some((job) => isOpen(job) && fitsMode(job) && isFresh(job));
  mode = modeBefore;
  return found;
};

const countText = (plate) => {
  const queue = companyQueue(plate),
    fresh = queue.filter((company) => hasNewJob(company, plate)).length,
    older = queue.length - fresh,
    again = queue.length ? 0 : likedCompanies(plate).length;
  return (
    [
      fresh && `${fresh} new`,
      older && (fresh ? `${older} from before` : `${older} out there`),
      again && `${again} I liked`,
    ]
      .filter(Boolean)
      .join(', ') || '0 out there'
  );
};

const todayBanner = () => {
  const plan = planOf(THIS_WEEK),
    jobIds = plan.days.includes(TODAY_NAME)
      ? plan.jobs.filter((id) => state.track[id] && !isSent(id))
      : [];
  return (
    jobIds.length > 0 &&
    el(
      'button',
      { id: 'today', className: 'today', onclick: () => goTo({ p: 'week' }) },
      `Today${plan.place ? ', ' + plan.place : ''} ›`,
      el('small', {}, 'I send: ' + jobIds.map((id) => state.track[id].t).join(', ')),
    )
  );
};
