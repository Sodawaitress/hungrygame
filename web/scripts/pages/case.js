const sendPanel = (job) => {
  const paragraphs = letterParagraphs(job);
  if (!paragraphs.length) return null;
  const letter = paragraphs.join('\n\n'),
    copyButton = el(
      'button',
      {
        id: 'all',
        className: 'main',
        onclick: async () => {
          try {
            await navigator.clipboard.writeText(letter);
            copyButton.textContent = 'Copied';
          } catch {
            const selection = getSelection(),
              range = document.createRange();
            range.selectNodeContents($('letter'));
            selection.removeAllRanges();
            selection.addRange(range);
            copyButton.textContent = 'Press copy';
          }
        },
      },
      'Copy all',
    );
  return [
    el('h3', { style: 'margin-top:0' }, 'What I send'),
    el(
      'blockquote',
      { id: 'letter' },
      paragraphs.map((paragraph) => el('p', { className: 'text' }, paragraph)),
    ),
    el(
      'div',
      { className: 'go' },
      copyButton,
      el(
        'a',
        { className: 'btn', href: job.url, target: '_blank', rel: 'noopener' },
        'Original ad',
      ),
      (state.track[job.id]?.stage || 0) < 2 &&
        el(
          'button',
          {
            id: 'sent',
            onclick: () =>
              updateAndFocus(view.p === 'chase' ? 'letter' : 'like', () => {
                state.track[job.id] ??= trackEntry(job);
                setStage(job.id, 2);
              }),
          },
          'I sent it',
        ),
    ),
  ];
};

/* everything they want, answered as someone who can. What can be checked stays blank until I fill it with the truth */
const CASES = {
  people: [
    'How are you with people?',
    'I am good with people. I listen, I speak plainly and I follow up.',
    'explained, served, sorted out…',
  ],
  data: [
    'What do you do with numbers?',
    'I turn messy numbers into something people can act on.',
    'tracked, counted, worked out…',
  ],
  code: [
    'What can you build?',
    'I write code that works and that other people can read.',
    'built, using…',
  ],
  run: [
    'What happens when it breaks?',
    'I keep systems running, and I stay calm when they stop.',
    'set up, fixed, looked after…',
  ],
  fix: [
    'How do you solve a hard one?',
    'I find the real cause before I touch anything.',
    'found out that… and changed…',
  ],
  make: [
    'What have you made?',
    'I make things properly, and I test them before I call them done.',
    'made, tested, improved…',
  ],
  hands: [
    'Can you do the hard work?',
    'I work hard on my feet, in any weather, and I turn up.',
    'lifted, picked, cooked, cleaned…',
  ],
  care: [
    'Can they rely on you?',
    'I am careful, I am on time and I finish what I start.',
    'checked, planned, kept…',
  ],
  own: [
    'What do you do when nobody tells you what to do?',
    'I start without being asked, and I learn fast.',
    'noticed… and started…',
  ],
  lead: [
    'Who followed you?',
    'I bring people together and I get the work done with them.',
    'organised, taught, decided…',
  ],
  other: ['Can you do this?', 'I can do this, and I am ready to start.', 'did, made, learned…'],
  paper: ['Is it on paper?', 'I hold', ''],
  years: ['How long?', 'I bring', ''],
  why: ['Why them?', '', ''],
};

const isWorkRight = (text) =>
  /right to (live and )?work|work(ing)? (rights|visa|permit|holiday)|visa|citizen|resident/i.test(
    text,
  );

/* an unread ad: what jobs in the same line of work ask for most, counted from the ads that were read */
const usualNeeds = (job) => {
  const counts = {};
  for (const other of JOBS)
    if (other.c.scene === job.c.scene)
      for (const group of new Set((other.needs || []).map((need) => need.group)))
        if (CASES[group]?.[2] && group !== 'other') counts[group] = (counts[group] || 0) + 1;
  return Object.entries(counts)
    .sort((one, other) => other[1] - one[1])
    .slice(0, 4)
    .map(([group]) => ({ id: 'g-' + group, k: group, list: [] }));
};

const casesOf = (job) => {
  const groups = new Map(),
    add = (key, need) => (groups.has(key) ? groups.get(key).push(need) : groups.set(key, [need]));
  for (const need of [...needsOf(job)].sort((one, other) => other.must - one.must))
    add(need.group === 'other' || need.group === 'paper' ? need.group + need.id : need.group, need);
  for (const need of job.licence || []) add('paper' + need.id, { ...need, group: 'paper' });
  return [
    { id: 'why', k: 'why', list: [] },
    ...(groups.size ? [] : usualNeeds(job)),
    ...[...groups.values()].map((list) => ({
      id: list[0].id,
      k: CASES[list[0].group] ? list[0].group : 'other',
      list,
    })),
  ];
};

const capitalise = (text) => {
  text = (text || '').trim();
  return text && text[0].toUpperCase() + text.slice(1);
};

const endSentence = (text) => {
  text = (text || '').trim();
  return text && !/[.!?…]$/.test(text) ? text + '.' : text;
};

const blanksOf = (item) =>
  item.k === 'why'
    ? ['why', 'near']
    : item.k === 'paper'
      ? ['paper']
      : item.k === 'years'
        ? ['n', 'of']
        : ['where', 'did', 'so'];

const scarFor = (item) =>
  newestCards().find(([, scar]) => item.list.some((need) => scar.needs.includes(need.id))) ||
  (item.k !== 'other' && newestCards().find(([, scar]) => scar.group === item.k));

/* finished words for one answer, or '' while something is still blank */
const answerText = (job, item) => {
  const draft = state.drafts[job.id + '|' + item.id],
    blanks = draft?.fill || {},
    firmName = companyShortName(job.c.name);
  if (blanks.out) return '';
  if (draft?.v?.length) return draft.v[1] ?? draft.v[0];
  if (blanksOf(item).every((blank) => blanks[blank]?.trim())) {
    if (item.k === 'why')
      return `I want to work at ${firmName} because ${endSentence(blanks.why)} ${endSentence(capitalise(blanks.near))}`;
    if (item.k === 'paper')
      return isWorkRight(item.list[0].what)
        ? `I can work in New Zealand: ${endSentence(blanks.paper)}`
        : `I hold ${endSentence(blanks.paper)}`;
    if (item.k === 'years') return `I bring ${blanks.n.trim()} years of ${endSentence(blanks.of)}`;
    return `${CASES[item.k][1]} At ${blanks.where.trim()}, I ${endSentence(blanks.did)} ${endSentence(capitalise(blanks.so))}`;
  }
  const scar = !Object.values(blanks).some((value) => value) && CASES[item.k][2] && scarFor(item);
  return scar
    ? [CASES[item.k][1], scar[1].did, scar[1].how, scar[1].result]
        .filter(Boolean)
        .map((text) => endSentence(capitalise(text)))
        .join(' ')
    : '';
};

const letterParagraphs = (job) => {
  const cases = casesOf(job),
    ids = cases.map((item) => item.id),
    more = Object.entries(state.drafts)
      .filter(
        ([key, draft]) =>
          key.startsWith(job.id + '|') &&
          draft.v?.length &&
          !ids.includes(key.slice(job.id.length + 1)) &&
          !cases.some((item) => item.list.some((need) => job.id + '|' + need.id === key)),
      )
      .map(([, draft]) => draft.v[1] ?? draft.v[0]);
  return [
    ...cases.map((item) => {
      const own = item.list
        .map((need) => state.drafts[job.id + '|' + need.id])
        .find((draft) => draft?.v?.length);
      return (
        answerText(job, item) ||
        (!state.drafts[job.id + '|' + item.id]?.fill?.out && own ? (own.v[1] ?? own.v[0]) : '')
      );
    }),
    ...more,
  ].filter(Boolean);
};

const caseKey = (job, item) => job.id + '|' + item.id;
const isLeftOut = (job, item) => !!state.drafts[caseKey(job, item)]?.fill?.out;
const isFilled = (item, blanks) => blanksOf(item).every((blank) => blanks[blank]?.trim());

const fillBlank = (job, item, blank, value) => {
  const key = caseKey(job, item),
    before = state.drafts[key] || {
      title: job.en,
      company: job.c.name,
      need: item.list.map((need) => need.quote || need.what).join(' '),
      v: [],
      at: TODAY,
    };
  state.drafts[key] = { ...before, at: TODAY, fill: { ...before.fill, [blank]: value } };
};

/* a filled answer becomes a scar, so the next company gets it for free */
const learnFromAnswer = (job, item) => {
  const draft = state.drafts[caseKey(job, item)],
    blanks = draft.fill;
  if (CASES[item.k][2] && isFilled(item, blanks)) {
    const scarKey = draft.card && state.cards[draft.card] ? draft.card : 'k-' + Date.now(),
      before = state.cards[scarKey];
    state.cards[scarKey] = {
      group: item.k,
      did: `At ${blanks.where.trim()}, I ${blanks.did.trim()}`,
      how: before?.how || '',
      result: blanks.so.trim(),
      needs: [...new Set([...(before?.needs || []), ...item.list.map((need) => need.id)])],
      raw: [
        { q: 'Where?', a: blanks.where },
        { q: 'What did I do?', a: blanks.did },
        { q: 'What changed?', a: blanks.so },
      ],
      at: TODAY,
    };
    draft.card = scarKey;
  }
  if (answerText(job, item) && state.track[job.id]?.stage === 0)
    state.track[job.id] = { ...state.track[job.id], stage: 1, since: TODAY };
};

/* one blank to fill in. It saves while I type, and learns when I leave it */
const blankField = (job, item, blank, hint, refresh) => {
  const field = el('textarea', {
      id: `f-${item.id}-${blank}`,
      className: 'gap',
      rows: 1,
      maxLength: 600,
      lang: 'en-NZ',
      spellcheck: true,
      placeholder: hint,
      'aria-label': hint,
      value: state.drafts[caseKey(job, item)]?.fill?.[blank] || '',
    }),
    fitHeight = () => {
      field.style.height = 'auto';
      field.style.height = field.scrollHeight + 2 + 'px';
    };
  field.oninput = () => {
    fillBlank(job, item, blank, field.value);
    fitHeight();
    clearTimeout(typingTimer);
    typingTimer = setTimeout(() => {
      saveState();
      refresh();
    }, 700);
  };
  field.onchange = () => {
    clearTimeout(typingTimer);
    fillBlank(job, item, blank, field.value);
    learnFromAnswer(job, item);
    saveState();
    refresh();
  };
  requestAnimationFrame(fitHeight);
  return field;
};

const leaveOutButton = (job, item) =>
  el(
    'button',
    {
      id: 'o-' + item.id,
      onclick: () =>
        updateAndFocus('n', () => {
          fillBlank(job, item, 'out', 1);
          saveState();
        }),
    },
    'Leave it out',
  );

/* the sentence with holes in it, a different one for each kind of question */
const blankSentence = (job, item, refresh) => {
  const [, claim, hint] = CASES[item.k],
    line = (text) => el('p', {}, text),
    blank = (name, hint) => blankField(job, item, name, hint, refresh),
    leaveOut = () => el('div', { className: 'do' }, leaveOutButton(job, item));
  if (item.k === 'why')
    return [
      line(`I want to work at ${companyShortName(job.c.name)} because`),
      blank('why', 'what they do that I care about'),
      line('I already know this world:'),
      blank('near', 'I ran…, I studied…, I use…'),
    ];
  if (item.k === 'paper') {
    const workRight = isWorkRight(item.list[0].what);
    return [
      line(workRight ? 'I can work in New Zealand:' : claim),
      blank(
        'paper',
        workRight ? 'the exact visa, and until when' : 'the exact name on the paper',
      ),
      leaveOut(),
    ];
  }
  if (item.k === 'years')
    return [
      line(claim),
      blank('n', 'how many'),
      line('years of'),
      blank('of', 'what kind of work'),
      leaveOut(),
    ];
  return [
    line(claim),
    line('At'),
    blank('where', 'which shop, school, project or job'),
    line('I'),
    blank('did', hint),
    blank('so', 'What changed? A number is best.'),
    leaveOut(),
  ];
};

/* already answered, by my own two versions or by a scar I had */
const finishedAnswer = (job, item, scar) => {
  const here = { p: 'chase', r: job.id, from: view.from };
  return [
    el('p', { className: 'text' }, answerText(job, item)),
    el(
      'div',
      { className: 'do' },
      scar
        ? [
            el('button', { onclick: () => goTo({ p: 'card', k: scar[0], from: here }) }, 'My scar'),
            el(
              'button',
              {
                id: 'u-' + item.id,
                onclick: () =>
                  updateAndFocus('f-' + item.id + '-where', () => {
                    fillBlank(job, item, 'where', ' ');
                    saveState();
                  }),
              },
              'Use another',
            ),
          ]
        : cardFor(item.id) &&
            el(
              'button',
              { onclick: () => goTo({ p: 'write', r: job.id, n: item.id, from: here }) },
              'My two versions',
            ),
      item.k !== 'why' && leaveOutButton(job, item),
    ),
  ];
};

const caseItem = (job, item, refresh) => {
  const draft = state.drafts[caseKey(job, item)],
    [question, , hint] = CASES[item.k],
    versions = draft?.v?.length,
    touched = Object.values(draft?.fill || {}).some(Boolean),
    scar = hint && !versions && !touched && scarFor(item);
  return el(
    'li',
    { className: 'need case' },
    el('h3', {}, question),
    item.list.length > 0 &&
      el(
        'p',
        { className: 'said' },
        item.list.slice(0, 3).map((need) => el('span', {}, need.quote || need.what)),
      ),
    versions || scar ? finishedAnswer(job, item, scar) : blankSentence(job, item, refresh),
  );
};

const caseTitle = (count, wasRead) => {
  if (wasRead)
    return count === 1
      ? 'They want one thing. I am it.'
      : `They want ${count} things. I am all ${count}.`;
  return count
    ? `Jobs like this want ${count} things most. I am all ${count}.`
    : 'I make my case';
};

const backToArena = () =>
  backButton(PAGE_NAMES[view.from?.p] || 'Arena', view.from || { p: 'week' });

/* a job I am writing a real letter for: the letter is the page */
const letterPage = (job, papers) => {
  const company = job.c;
  return [
    backToArena(),
    el(
      'div',
      { className: 'split stack' },
      el('div', { className: 'stack' }, letterLand(job, papers)),
      el(
        'div',
        { className: 'stack' },
        el(
          'article',
          { className: 'panel in' },
          openingLine(company.say || papers.say, company.name),
          el('h2', {}, job.en),
          el('p', { className: 'name' }, company.name),
          jobTags(job, 1),
          company.line ? el('p', {}, company.line) : whoTheyAre(company),
        ),
        el('article', { className: 'panel in' }, papersPanel(job, papers)),
      ),
    ),
  ];
};

const theirSide = (job, wasRead) => {
  const company = job.c;
  return el(
    'article',
    { className: 'panel in' },
    GAME_ON && [monsterCard(company, job), healthBar(job)],
    openingLine(company.say, company.name),
    el('h2', {}, job.en),
    el('p', { className: 'name' }, company.name),
    jobTags(job, 1),
    el('h3', {}, 'Who are they?'),
    company.line ? el('p', {}, company.line) : whoTheyAre(company),
    el(
      'p',
      { className: 'links' },
      externalLink('Original ad', job.url),
      company.site && externalLink('Company website', company.site),
    ),
    !wasRead && askedFor(job),
  );
};

const casePage = () => {
  const job = JOBS.find((job) => job.id === view.r);
  if (!job) return weekPage();
  const papers = papersFor(job);
  if (papers?.parts.length && letterFile(papers)) {
    const part = papers.parts.find((part) => part.id === view.at);
    return part
      ? placePage(papers, part, { p: 'chase', r: job.id, from: view.from }, 'My letter')
      : letterPage(job, papers);
  }
  const wasRead = needsOf(job).length > 0 || job.licence?.length > 0,
    cases = casesOf(job),
    wanted = cases.filter((item) => !isLeftOut(job, item)),
    letterBox = el('div'),
    sendBox = el('article', { className: 'panel in' }, letterBox),
    tally = el('p', { className: 'gain', role: 'status' }),
    refresh = () => {
      letterBox.replaceChildren(...[sendPanel(job)].flat(3).filter(Boolean));
      sendBox.hidden = !letterBox.childNodes.length;
      const ready = wanted.filter((item) => answerText(job, item)).length;
      tally.textContent = `${ready} of ${wanted.length} ready`;
    },
    bringBack = () =>
      updateAndFocus('n', () => {
        for (const item of cases) if (isLeftOut(job, item)) fillBlank(job, item, 'out', 0);
        saveState();
      });
  refresh();
  return [
    backToArena(),
    el(
      'div',
      { className: 'split stack' },
      el('div', { className: 'stack' }, theirSide(job, wasRead), sendBox),
      el(
        'article',
        { className: 'panel in' },
        el('h2', {}, caseTitle(wanted.length - 1, wasRead)),
        tally,
        el(
          'ul',
          { style: 'padding:0;margin:0' },
          wanted.map((item) => caseItem(job, item, refresh)),
        ),
        wanted.length < cases.length &&
          el('button', { onclick: bringBack }, `Bring back ${cases.length - wanted.length}`),
      ),
    ),
    nextBar(),
  ];
};
