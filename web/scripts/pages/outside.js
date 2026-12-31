/* the way out: people I can meet, letters others really sent, links I found myself. It never writes for me */
let theOutside = null;

const withOutside = (show) => {
  if (theOutside) return show();
  callApi('/api/outside')
    .then((doors) => {
      theOutside = doors;
      if (view.p === 'out') render();
    })
    .catch(() => {});
  return [el('p', {}, '…')];
};

const timeOf = (moment) =>
  new Date(moment)
    .toLocaleTimeString('en-NZ', { hour: 'numeric', minute: '2-digit' })
    .replace(':00', '');

const dayOf = (moment) =>
  new Date(moment).toLocaleDateString('en-NZ', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  });

/* one name, every place that has it, and the next day there */
const comingGroups = () =>
  [...new Set(theOutside.days.map((group) => group.what))].map((name) =>
    el(
      'div',
      { className: 'need' },
      el('h3', {}, name),
      theOutside.days
        .filter((group) => group.what === name)
        .map(({ where, url, days: [next] }) =>
          el(
            'p',
            {},
            externalLink(where || 'Where?', url),
            ` ${dayOf(next.start)}, ${timeOf(next.start)} to ${timeOf(next.end)}`,
          ),
        ),
    ),
  );

const doorOut = (door) =>
  el(
    'div',
    { className: 'need' },
    el('h3', {}, externalLink(door.what, door.url)),
    door.where && el('p', {}, door.where),
    door.about && el('p', {}, door.about),
    door.checked && el('p', { className: 'meta' }, `Checked ${shortDate(door.checked)}`),
  );

const foundLinks = () => {
  const link = el('input', {
      id: 'found-link',
      className: 'field',
      type: 'url',
      maxLength: 2000,
      placeholder: 'https://',
      'aria-label': 'A link I found',
    }),
    why = el('input', {
      className: 'field',
      maxLength: 300,
      placeholder: 'What stopped me here? Any language.',
      'aria-label': 'What stopped me here?',
    }),
    status = el('p', { className: 'warn', role: 'status' }),
    send = async (change) => {
      try {
        theOutside.found = await callApi('/api/outside', change);
        updateAndFocus('found-link', () => {});
      } catch {
        status.textContent = 'It did not go in. Is it a whole link?';
      }
    };
  return panel(
    el('h2', {}, 'I found this'),
    link,
    why,
    el(
      'div',
      { className: 'go' },
      el(
        'button',
        { className: 'main', onclick: () => send({ url: link.value, why: why.value }) },
        'I keep it',
      ),
    ),
    status,
    theOutside.found.map((kept) =>
      el(
        'div',
        { className: 'need jar' },
        el(
          'div',
          { className: 'do' },
          el('h3', {}, externalLink(kept.why || new URL(kept.url).hostname, kept.url)),
          el(
            'button',
            { 'aria-label': 'I throw it away', onclick: () => send({ url: kept.url, drop: 1 }) },
            icon('cross'),
          ),
        ),
        el('p', { className: 'meta' }, new URL(kept.url).hostname),
      ),
    ),
  );
};

/* any door at all, like following a stranger's links page */
const anyDoor = () => {
  const doors = [...theOutside.rooms.flatMap((room) => room.doors), ...theOutside.found];
  return (
    doors.length > 1 &&
    el(
      'button',
      {
        className: 'big',
        onclick: () =>
          open(doors[Math.floor(Math.random() * doors.length)].url, '_blank', 'noopener'),
      },
      'Any door',
    )
  );
};

const outsidePage = () => [
  backButton('Tribute', { p: 'me' }),
  ...withOutside(() => [
    panel(
      el('h2', {}, 'Out there'),
      comingGroups(),
      theOutside.quiet && el('p', { className: 'warn' }, 'The library did not answer just now.'),
      anyDoor(),
    ),
    foundLinks(),
    ...theOutside.rooms.map((room) => panel(el('h2', {}, room.name), room.doors.map(doorOut))),
  ]),
];

/* opens beside my writing, so my words stay where they are */
const wayOut = () =>
  el(
    'a',
    { className: 'btn', href: addressOf({ p: 'out' }), target: '_blank', rel: 'noopener' },
    'I look outside',
  );
