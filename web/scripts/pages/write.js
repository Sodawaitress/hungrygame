let typingTimer;

/* what I am writing about: the demand, the scar that answers it, and my versions so far */
const writingTask = () => {
  const job = JOBS.find((job) => job.id === view.r),
    myNeed = findNeed(view.n),
    key = view.r + '|' + view.n,
    draft = state.drafts[key];
  if (!myNeed && !draft) return null;
  const cards = newestCards().filter(([, card]) => card.needs.includes(view.n));
  return {
    key,
    draft,
    myNeed,
    cards,
    chosen: cards.find(([key]) => key === (view.card || draft?.card)) || cards[0],
    from: view.from || { p: 'me' },
    title: job?.en || draft?.title || 'Job',
    company: job?.c.name || draft?.company || '',
    need: myNeed?.quote || myNeed?.what || draft.need,
  };
};

const saveDraft = ({ key, title, company, need }, changes) => {
  state.drafts[key] = { title, company, need, v: [], at: TODAY, ...state.drafts[key], ...changes };
  saveState();
};

const goToStep = (step) => goTo({ ...view, step, seen: 0 });

const needLine = (task) => el('p', { className: 'said' }, el('b', {}, task.need), task.company);

const EXAMPLE = {
  opening: 'At the bike shop ',
  sentences: [
    ['I showed every visitor how to use the gears before they rode off.', 1],
    [' People kept calling from the trail, so I drew the gears on a card. ', 0],
    ['After that the phone rang about once a week, not every day.', 2],
    [' ', 0],
    ['Your ad asks for someone who explains things clearly. That card is how I do it.', 3],
  ],
  marks: ['What Ana did', 'What changed', 'What the ad asks for'],
};

const exampleAfter = () => [
  el('h3', { id: 'nowh', tabIndex: -1 }, 'Now'),
  el(
    'blockquote',
    {},
    EXAMPLE.opening,
    EXAMPLE.sentences.map(([text, mark]) =>
      mark ? el('mark', {}, el('sup', {}, mark), ' ' + text) : text,
    ),
  ),
  el(
    'ol',
    { className: 'key' },
    EXAMPLE.marks.map((mark, index) => el('li', {}, el('b', {}, index + 1), mark)),
  ),
  el('button', { id: 'mine', className: 'big', onclick: () => goToStep(2) }, 'Write mine'),
];

const exampleStep = () => {
  const showAfter = () => {
    view = { ...view, seen: 1 };
    updateAndFocus('nowh', () => {});
  };
  return el(
    'article',
    { className: 'panel in' },
    el('span', { className: 'tag' }, 'Made-up example'),
    el('h2', { style: 'margin-top:12px' }, 'Ana hires out bikes'),
    el('p', { className: 'said' }, 'The ad: “Explain things clearly to customers.”'),
    el('h3', {}, 'First'),
    el(
      'blockquote',
      {},
      'I am friendly and have great communication skills. I worked at a bike hire shop and helped customers.',
    ),
    view.seen
      ? exampleAfter()
      : el('button', { id: 'ok', className: 'big', onclick: showAfter }, 'Next'),
  );
};

const noScarYet = (task) =>
  el(
    'article',
    { className: 'panel in' },
    needLine(task),
    el('h2', {}, 'I have no scar for this yet.'),
    task.myNeed &&
      el(
        'button',
        { className: 'big', onclick: () => goTo({ p: 'ask', n: view.n, from: task.from }) },
        'Answer',
      ),
  );

const firstVersionStep = (task) => {
  const { key, draft, cards, chosen } = task,
    card = chosen[1],
    id = `w-${key}-2`,
    field = textArea(id, 'My turn', 2000, draft?.v?.[0] || ''),
    save = () => {
      clearTimeout(typingTimer);
      const text = field.value.trim();
      if (text) saveDraft(task, { card: chosen[0], v: [text, ...(draft?.v?.slice(1) || [])] });
    };
  field.addEventListener('input', () => {
    clearTimeout(typingTimer);
    typingTimer = setTimeout(save, 1000);
  });
  const chooseCard = (key, index) => {
    save();
    view = { ...view, card: key };
    updateAndFocus('c' + index, () => {});
  };
  const done = () => {
    save();
    delete typedText[id];
    goToStep(3);
  };
  const seeExample = () => {
    save();
    goToStep(1);
  };
  const cardButton = ([key, card], index) =>
    el(
      'button',
      {
        id: 'c' + index,
        'aria-pressed': String(key === chosen[0]),
        onclick: () => chooseCard(key, index),
      },
      shorten(card.did).slice(0, 32),
    );
  return el(
    'div',
    { className: 'stack' },
    el(
      'article',
      { className: 'panel in' },
      needLine(task),
      cards.length > 1 &&
        el('div', { className: 'chips', style: 'margin-bottom:14px' }, cards.map(cardButton)),
      [card.did, card.how, card.result]
        .filter(Boolean)
        .map((text) => el('p', { className: 'text' }, text)),
    ),
    el(
      'article',
      { className: 'panel in' },
      el('h2', {}, 'My turn'),
      field,
      el(
        'div',
        { className: 'go' },
        enableWhenFilled(
          field,
          el('button', { id: 'ok', className: 'main', onclick: done }, 'Done'),
        ),
        el('button', { onclick: seeExample }, 'Example'),
      ),
    ),
  );
};

/* one question back about what I wrote, then I write it again */
const secondVersionStep = (task) => {
  const { key, draft, chosen, title, need } = task,
    [first, second] = draft.v,
    id = `w-${key}-3`,
    question =
      draft.q ||
      askBack(first, chosen?.[1], { title, company: companyShortName(task.company), need }),
    field = textArea(id, question.q, 2000, second ?? first),
    finish = (text) => {
      saveDraft(task, { q: question, v: [first, text] });
      delete typedText[id];
      goToStep(4);
    };
  const dontKnow = () => {
    view = { ...view, dunno: 1 };
    updateAndFocus('dk', () => {});
  };
  return el(
    'article',
    { className: 'panel in' },
    needLine(task),
    el('h2', { className: 'ask' }, question.q),
    ['number', 'much'].includes(question.k) &&
      (view.dunno
        ? el('p', { role: 'status', id: 'dk', tabIndex: -1 }, 'Then leave the number out.')
        : el('p', {}, el('button', { onclick: dontKnow }, 'I don’t know'))),
    field,
    el(
      'div',
      { className: 'go' },
      enableWhenFilled(
        field,
        el(
          'button',
          { id: 'ok', className: 'main', onclick: () => finish(field.value.trim()) },
          'Save',
        ),
      ),
      el('button', { onclick: () => finish(first) }, 'Leave it as it is'),
    ),
  );
};

const compareStep = (task) => {
  const [first, second] = task.draft.v,
    isUnchanged = first === second,
    [firstMarks, secondMarks] = wordDiff(first, second),
    showMarks = (words, tag) =>
      el(
        'blockquote',
        {},
        words.map(([word, isChanged]) => [isChanged ? el(tag, {}, word) : word, ' ']),
      );
  return [
    needLine(task),
    el(
      'div',
      { className: 'two' },
      !isUnchanged &&
        el(
          'article',
          { className: 'panel in' },
          el('h3', {}, 'First'),
          showMarks(firstMarks, 'del'),
        ),
      el(
        'article',
        { className: 'panel in last' },
        el('h3', {}, 'Now'),
        isUnchanged
          ? [
              el('blockquote', { className: 'text', id: 'final' }, second),
              el('p', { className: 'meta', style: 'margin-top:10px' }, 'Not a word changed.'),
            ]
          : showMarks(secondMarks, 'ins'),
      ),
    ),
    el(
      'div',
      { className: 'go' },
      copyTextButton(
        { id: 'copy' },
        'Copy',
        second,
        () => $('final') || $('m').querySelector('.last blockquote'),
      ),
      task.chosen && el('button', { onclick: () => goToStep(3) }, 'Change it'),
      el(
        'button',
        { id: 'done', className: 'main', onclick: () => goTo(task.from) },
        'Back to the job',
      ),
    ),
  ];
};

/* the example, my first version, one question back, both side by side */
const currentStep = ({ draft }) => {
  if (view.step) return view.step;
  if (draft?.v?.[1] != null) return 4;
  return draft?.v?.[0] || Object.keys(state.drafts).length ? 2 : 1;
};

const writePage = () => {
  const task = writingTask();
  if (!task) return mePage();
  const step = currentStep(task),
    needsScar = !task.chosen && (step === 2 || step === 3),
    show = needsScar
      ? noScarYet
      : { 1: exampleStep, 2: firstVersionStep, 3: secondVersionStep }[step] || compareStep;
  return [backButton(task.title, task.from), show(task)].flat();
};
