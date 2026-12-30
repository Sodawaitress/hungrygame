const whatIsMissing = (papers) => {
  const empty = papers.parts.find((part) => !myText(papers, part).trim()),
    blank = papers.parts.find((part) => myText(papers, part).includes('___')),
    borrowed = papers.parts.find((part) => hasBorrowedLine(papers, part)),
    hole = papers.parts.map((part) => myText(papers, part).match(/\p{Script=Han}+/u)).find(Boolean);
  return empty
    ? `Still empty: ${empty.ask}`
    : hole
      ? `A hole is left: ${hole[0]}`
      : blank
        ? `A blank is left: ${blank.ask}`
        : borrowed
          ? `Someone else’s line is still in here: ${borrowed.ask}`
          : '';
};

const letterLand = (job, papers) => {
  const written = papers.parts.filter((part) => myText(papers, part).trim()),
    all = written.length === papers.parts.length;
  for (const part of papers.parts)
    if (readDraft(draftKey(papers.dir, part.id)) !== null)
      savePart(papers, part, myText(papers, part), () => {});
  return [
    el(
      'article',
      { className: 'panel', id: 'land' },
      monsterCard(job.c, job),
      el(
        'div',
        { className: 'in' },
        healthBar(job),
        el('h2', {}, 'My letter'),
        el(
          'p',
          { className: 'meta' },
          all
            ? whatIsMissing(papers) || 'All mine.'
            : `${written.length} of ${papers.parts.length} written`,
        ),
        el(
          'div',
          { className: 'places' },
          papers.parts.map((part, index) =>
            el(
              'button',
              {
                className: written.includes(part) ? 'been' : '',
                style: `background:${PLACES[index % 4][0]}`,
                onclick: () => goTo({ p: 'chase', r: job.id, at: part.id, from: view.from }),
              },
              placePicture(index),
              el('span', {}, part.ask),
              hasBorrowedLine(papers, part)
                ? el('small', {}, 'Not all mine yet')
                : part.notes.some(
                    (note) => note.from && myText(papers, part).includes(note.from),
                  ) && el('small', {}, 'Polish'),
            ),
          ),
        ),
      ),
    ),
    written.length > 0 &&
      el(
        'article',
        { className: 'panel in letter' },
        written.map((part) => el('p', { lang: 'en-NZ' }, myText(papers, part))),
        all &&
          el(
            'div',
            { className: 'go' },
            pdfButton(papers, letterFile(papers).name, 'pdf', () => whatIsMissing(papers)),
          ),
      ),
  ];
};

/* what I dug up lies at the question it can answer; when a letter has no such question it lies at the first one */
const acornsFor = (papers, part) =>
  (papers.acorns || [])
    .filter(
      (acorn) =>
        papers.sites ||
        acorn.k === part.id ||
        (part === papers.parts[0] && !papers.parts.some((other) => other.id === acorn.k)),
    )
    .slice(0, 12);

const thingsAt = (papers, part) => {
  const mine = papers.parts.map((other) => myText(papers, other).toLowerCase()).join(' ');
  return [
    ...part.need.map((text) => ({ k: 'leaf', t: text })),
    ...part.facts.map((text) => ({ k: 'nut', t: text })),
    ...part.before.map((text) => ({ k: 'nut', t: text, old: 1 })),
    ...acornsFor(papers, part).map((acorn) => ({
      k: 'nut',
      t: acorn.t,
      where: acorn.where,
      id: 'nut|' + acorn.id,
    })),
    ...part.voices.map((voice) => ({ k: 'feather', t: voice.who, v: voice })),
    ...papers.pantry
      .filter((berry) => !mine.includes(berry.word.toLowerCase()))
      .slice(0, 4)
      .map((berry) => ({ k: 'berry', t: berry.word, w: berry })),
  ]
    .map((thing) => ({ ...thing, id: thing.id || thing.k + '|' + (thing.v?.url || thing.t) }))
    .sort((one, other) => hashOf(one.id) - hashOf(other.id));
};

const placePage = (papers, part, home, name) => {
  let saveTimer;
  const index = papers.parts.indexOf(part),
    key = draftKey(papers.dir, part.id),
    saveNote = el('span', { className: 'meta', role: 'status' }),
    field = el('textarea', {
      id: 'w-' + part.id,
      lang: 'en-NZ',
      spellcheck: true,
      maxLength: part.max || 5000,
      'aria-label': part.ask,
      placeholder: 'My words. Any language, any order.',
      value: myText(papers, part),
    }),
    save = () => {
      clearTimeout(saveTimer);
      if (readDraft(key) !== null)
        savePart(papers, part, field.value, (text) => (saveNote.textContent = text));
    },
    noteBox = el('div');
  field.oninput = () => {
    storeDraft(key, field.value);
    saveNote.textContent =
      part.max && part.max - field.value.length < 60 ? `${part.max - field.value.length} left` : '';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save, 800);
  };
  field.onblur = save;
  if (readDraft(key) !== null) save();
  const insert = (text) => {
    const cursor = field.selectionStart ?? field.value.length;
    field.value =
      field.value.slice(0, cursor) +
      (cursor && !/\s$/.test(field.value.slice(0, cursor)) ? ' ' : '') +
      text +
      field.value.slice(cursor);
    field.setSelectionRange(cursor + text.length + 1, cursor + text.length + 1);
    field.oninput();
    field.dispatchEvent(new Event('input'));
    field.focus();
  };
  /* anything in my pocket can be dragged into my text, or tapped on a phone */
  const pocketButton = (text, className, ...kids) =>
    el(
      'button',
      {
        className: className,
        draggable: true,
        ondragstart: (box) => box.dataTransfer.setData('text/plain', text),
        onclick: () => insert(text),
      },
      ...kids,
      text,
    );
  const showPolish = () =>
    noteBox.replaceChildren(
      ...part.notes
        .filter((note) => note.from && field.value.split(note.from).length === 2)
        .map((note) =>
          el(
            'div',
            { className: 'note' },
            el('p', {}, el('del', {}, note.from), ' ', el('ins', {}, note.to)),
            el('p', { className: 'meta' }, note.why),
            el(
              'div',
              { className: 'do' },
              el(
                'button',
                {
                  onclick: () => {
                    field.value = field.value.replace(note.from, () => note.to);
                    part.notes = part.notes.filter((other) => other !== note);
                    field.oninput();
                    showPolish();
                  },
                },
                'I take it',
              ),
              el(
                'button',
                {
                  onclick: () => {
                    part.notes = part.notes.filter((thing) => thing !== note);
                    showPolish();
                  },
                },
                'Mine stays',
              ),
            ),
          ),
        ),
    );
  showPolish();
  const things = thingsAt(papers, part),
    ground = el('div', { className: 'ground' }),
    found = el('div', { className: 'found', tabIndex: -1 }),
    pocket = el('div', { className: 'pocket' }),
    warning = el('p', { className: 'warn', role: 'status' }),
    isPicked = (text) => part.pocket.includes(text.id);
  const carry = async (change) => {
    const before = part.pocket;
    part.pocket = change.drop
      ? before.filter((text) => text !== change.drop)
      : [...new Set([...before, ...change.add])];
    arrange();
    try {
      part.pocket = await callApi('/api/pocket', { dir: papers.dir, id: part.id, ...change });
      warning.textContent = '';
    } catch {
      part.pocket = before;
      warning.textContent = 'My pocket did not hold it. I try again.';
    }
    arrange();
  };
  const keptLineField = (text) => {
    const input = el('input', {
      className: 'field',
      maxLength: 600,
      lang: 'en',
      placeholder: 'A line I like',
      'aria-label': 'A line I like',
      onkeydown: async (box) => {
        if (box.key !== 'Enter' || box.isComposing || !input.value.trim()) return;
        try {
          part.kept = await callApi('/api/line', { id: part.id, text: input.value });
          input.value = '';
          arrange();
        } catch {
          input.setAttribute('aria-invalid', 'true');
        }
      },
    });
    return input;
  };
  const pickUp = (text) => {
    found.replaceChildren(
      ...[
        el(
          'div',
          { className: 'do' },
          thingPicture(text.k),
          el(
            'p',
            { className: 'name' },
            text.v
              ? text.v.who
              : text.where
                ? text.where
                : text.old
                  ? 'Me, before'
                  : THINGS[text.k][1],
          ),
          el(
            'button',
            { 'aria-label': 'I close it', onclick: () => found.replaceChildren() },
            icon('cross'),
          ),
        ),
        text.v
          ? [
              el('p', { className: 'meta' }, text.v.when),
              el('p', {}, text.v.move),
              el('div', { className: 'do' }, externalLink('Read it', text.v.url)),
              keptLineField(text),
            ]
          : el('p', { className: 'text' }, text.t),
        text.w?.why && el('p', { className: 'meta' }, text.w.why),
        el(
          'div',
          { className: 'do' },
          !text.v &&
            el('button', { className: 'main', onclick: () => insert(text.t) }, 'Into my words'),
          el(
            'button',
            {
              onclick: () => {
                found.replaceChildren();
                carry({ drop: text.id });
              },
            },
            'I leave it here',
          ),
        ),
      ]
        .flat()
        .filter(Boolean),
    );
    found.focus({ preventScroll: true });
    found.scrollIntoView({ block: 'nearest' });
  };
  const arrange = () => {
    const left = things.filter((text) => !isPicked(text));
    ground.hidden = !left.length;
    ground.replaceChildren(
      ...things.map((text) => {
        const hash = hashOf(text.id);
        return el(
          'button',
          {
            className: 'thing' + (isPicked(text) ? ' gone' : ''),
            'aria-label': THINGS[text.k][0],
            disabled: isPicked(text),
            style: `translate:${(hash % 13) - 6}px ${((hash >>> 4) % 15) - 7}px;rotate:${((hash >>> 8) % 50) - 25}deg`,
            onclick: () => {
              pickUp(text);
              carry({ add: [text.id] });
            },
          },
          thingPicture(text.k),
        );
      }),
    );
    pickAll.hidden = left.length < 2;
    const picked = things.filter(isPicked);
    pocket.replaceChildren(
      ...(picked.length + part.kept.length
        ? [
            el('p', { className: 'name' }, 'In my pocket'),
            el(
              'div',
              { className: 'true' },
              picked.map((text) =>
                text.v || text.t.length > 90
                  ? el(
                      'button',
                      { className: 'fact', onclick: () => pickUp(text) },
                      thingPicture(text.k),
                      text.v ? text.t : text.t.slice(0, 60) + '…',
                    )
                  : pocketButton(text.t, 'fact', thingPicture(text.k)),
              ),
            ),
            part.kept.map((line) =>
              el(
                'div',
                { className: 'kept' },
                pocketButton(line, 'shape'),
                el(
                  'button',
                  {
                    'aria-label': 'I drop this line',
                    onclick: async () => {
                      try {
                        part.kept = await callApi('/api/line', {
                          id: part.id,
                          text: line,
                          drop: 1,
                        });
                        arrange();
                      } catch {}
                    },
                  },
                  icon('cross'),
                ),
              ),
            ),
          ]
        : []),
    );
  };
  const pickAll = el(
    'button',
    { className: 'every', onclick: () => carry({ add: things.map((text) => text.id) }) },
    'I pick up everything',
  );
  arrange();
  const forager = wordForager(papers, part, field),
    clock = (running) => {
      forager.clock(running);
      for (const box of [scenery, pocket, found]) box.classList.toggle('away', running);
    },
    scenery = el('div', {}, ground, pickAll);
  return [
    backButton(name, home),
    el(
      'div',
      { className: 'place' },
      el(
        'article',
        { className: 'panel in here', style: `background:${PLACES[index % 4][0]}` },
        el('div', { className: 'top' }, el('h2', {}, part.ask), placePicture(index)),
        scenery,
      ),
      el(
        'article',
        { className: 'panel in desk' },
        found,
        part.steps.length > 0 &&
          el(
            'ol',
            {},
            part.steps.map((step) => el('li', {}, step)),
          ),
        field,
        el('div', { className: 'do' }, part.drill && drillTimer(part.drill, clock), saveNote),
        warning,
        pocket,
        forager.box,
        noteBox,
        el('button', { className: 'big', onclick: () => goTo(home) }, 'I walk on'),
      ),
    ),
  ];
};
