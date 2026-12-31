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

/* where I write. It saves by itself, and `insert` puts words at the cursor */
const writingField = (papers, part) => {
  let saveTimer;
  const key = draftKey(papers.dir, part.id),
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
    insert = (text) => {
      const cursor = field.selectionStart ?? field.value.length,
        before = field.value.slice(0, cursor),
        after = cursor + text.length + 1;
      field.value =
        before + (cursor && !/\s$/.test(before) ? ' ' : '') + text + field.value.slice(cursor);
      field.setSelectionRange(after, after);
      field.oninput();
      field.dispatchEvent(new Event('input'));
      field.focus();
    };
  field.oninput = () => {
    storeDraft(key, field.value);
    const left = part.max && part.max - field.value.length;
    saveNote.textContent = part.max && left < 60 ? `${left} left` : '';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save, 800);
  };
  field.onblur = save;
  if (readDraft(key) !== null) save();
  return { field, saveNote, insert };
};

/* polish, one phrase at a time: I take it or mine stays */
const polishNotes = (part, field) => {
  const box = el('div'),
    done = (note) => {
      part.notes = part.notes.filter((other) => other !== note);
      show();
    },
    take = (note) => {
      field.value = field.value.replace(note.from, () => note.to);
      field.oninput();
      done(note);
    },
    noteCard = (note) =>
      el(
        'div',
        { className: 'note' },
        el('p', {}, el('del', {}, note.from), ' ', el('ins', {}, note.to)),
        el('p', { className: 'meta' }, note.why),
        el(
          'div',
          { className: 'do' },
          el('button', { onclick: () => take(note) }, 'I take it'),
          el('button', { onclick: () => done(note) }, 'Mine stays'),
        ),
      ),
    show = () =>
      box.replaceChildren(
        ...part.notes
          .filter((note) => note.from && field.value.split(note.from).length === 2)
          .map(noteCard),
      );
  show();
  return box;
};

/* a line I copy from a real person's page; it can be kept */
const keptLineField = (part, whenKept) => {
  const input = el('input', {
    className: 'field',
    maxLength: 600,
    lang: 'en',
    placeholder: 'A line I like',
    'aria-label': 'A line I like',
    onkeydown: async (event) => {
      if (event.key !== 'Enter' || event.isComposing || !input.value.trim()) return;
      try {
        part.kept = await callApi('/api/line', { id: part.id, text: input.value });
        input.value = '';
        whenKept();
      } catch {
        input.setAttribute('aria-invalid', 'true');
      }
    },
  });
  return input;
};

const nameOfThing = (thing) =>
  thing.v?.who || thing.where || (thing.old ? 'Me, before' : THINGS[thing.k][1]);

/* what I am holding: read it, use it, or leave it */
const thingInHand = (part, thing, { insert, close, leave, whenKept }) =>
  [
    el(
      'div',
      { className: 'do' },
      thingPicture(thing.k),
      el('p', { className: 'name' }, nameOfThing(thing)),
      el('button', { 'aria-label': 'I close it', onclick: close }, icon('cross')),
    ),
    thing.v
      ? [
          el('p', { className: 'meta' }, thing.v.when),
          el('p', {}, thing.v.move),
          el('div', { className: 'do' }, externalLink('Read it', thing.v.url)),
          keptLineField(part, whenKept),
        ]
      : el('p', { className: 'text' }, thing.t),
    thing.w?.why && el('p', { className: 'meta' }, thing.w.why),
    el(
      'div',
      { className: 'do' },
      !thing.v &&
        el('button', { className: 'main', onclick: () => insert(thing.t) }, 'Into my words'),
      el('button', { onclick: leave }, 'I leave it here'),
    ),
  ]
    .flat()
    .filter(Boolean);

/* anything in my pocket can be dragged into my text, or tapped on a phone */
const pocketButton = (text, className, insert, ...picture) =>
  el(
    'button',
    {
      className,
      draggable: true,
      ondragstart: (event) => event.dataTransfer.setData('text/plain', text),
      onclick: () => insert(text),
    },
    ...picture,
    text,
  );

const keptLine = (part, line, insert, whenDropped) =>
  el(
    'div',
    { className: 'kept' },
    pocketButton(line, 'shape', insert),
    el(
      'button',
      {
        'aria-label': 'I drop this line',
        onclick: async () => {
          try {
            part.kept = await callApi('/api/line', { id: part.id, text: line, drop: 1 });
            whenDropped();
          } catch {}
        },
      },
      icon('cross'),
    ),
  );

/* things lie on the ground, always at the same spot; I pick them up and they are in my pocket */
const thingOnGround = (thing, picked, pickUp) => {
  const hash = hashOf(thing.id);
  return el(
    'button',
    {
      className: 'thing' + (picked ? ' gone' : ''),
      'aria-label': THINGS[thing.k][0],
      disabled: picked,
      style: `translate:${(hash % 13) - 6}px ${((hash >>> 4) % 15) - 7}px;rotate:${((hash >>> 8) % 50) - 25}deg`,
      onclick: pickUp,
    },
    thingPicture(thing.k),
  );
};

const groundAndPocket = (papers, part, insert) => {
  const things = thingsAt(papers, part),
    ground = el('div', { className: 'ground' }),
    found = el('div', { className: 'found', tabIndex: -1 }),
    pocket = el('div', { className: 'pocket' }),
    warning = el('p', { className: 'warn', role: 'status' }),
    isPicked = (thing) => part.pocket.includes(thing.id),
    pickAll = el(
      'button',
      { className: 'every', onclick: () => carry({ add: things.map((thing) => thing.id) }) },
      'I pick up everything',
    ),
    scenery = el('div', {}, ground, pickAll);
  const carry = async (change) => {
    const before = part.pocket;
    part.pocket = change.drop
      ? before.filter((id) => id !== change.drop)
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
  const close = () => found.replaceChildren();
  const lookAt = (thing) => {
    const leave = () => {
      close();
      carry({ drop: thing.id });
    };
    found.replaceChildren(...thingInHand(part, thing, { insert, close, leave, whenKept: arrange }));
    found.focus({ preventScroll: true });
    found.scrollIntoView({ block: 'nearest' });
  };
  const pocketThing = (thing) =>
    thing.v || thing.t.length > 90
      ? el(
          'button',
          { className: 'fact', onclick: () => lookAt(thing) },
          thingPicture(thing.k),
          thing.v ? thing.t : thing.t.slice(0, 60) + '…',
        )
      : pocketButton(thing.t, 'fact', insert, thingPicture(thing.k));
  const arrange = () => {
    const picked = things.filter(isPicked),
      left = things.length - picked.length;
    ground.hidden = !left;
    pickAll.hidden = left < 2;
    ground.replaceChildren(
      ...things.map((thing) =>
        thingOnGround(thing, isPicked(thing), () => {
          lookAt(thing);
          carry({ add: [thing.id] });
        }),
      ),
    );
    pocket.replaceChildren();
    if (picked.length + part.kept.length)
      pocket.append(
        el('p', { className: 'name' }, 'In my pocket'),
        el('div', { className: 'true' }, picked.map(pocketThing)),
        ...part.kept.map((line) => keptLine(part, line, insert, arrange)),
      );
  };
  arrange();
  return { scenery, found, pocket, warning };
};

/* one place in the letter: a question, what lies around it, and my words */
const placePage = (papers, part, home, name) => {
  const index = papers.parts.indexOf(part),
    { field, saveNote, insert } = writingField(papers, part),
    noteBox = polishNotes(part, field),
    { scenery, found, pocket, warning } = groundAndPocket(papers, part, insert),
    forager = wordForager(papers, part, field),
    clock = (running) => {
      forager.clock(running);
      for (const box of [scenery, pocket, found]) box.classList.toggle('away', running);
    };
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
        el(
          'div',
          { className: 'do' },
          part.drill && drillTimer(part.drill, clock),
          wayOut(),
          saveNote,
        ),
        warning,
        pocket,
        forager.box,
        noteBox,
        el('button', { className: 'big', onclick: () => goTo(home) }, 'I walk on'),
      ),
    ),
  ];
};
