const papersPanel = (job, papers) => [
  el('h3', { style: 'margin-top:0' }, 'My papers'),
  el(
    'ul',
    { className: 'rows' },
    papers.papers
      .filter((file) => !papers.parts.length || file !== letterFile(papers))
      .map((file) =>
        el(
          'li',
          {},
          el(
            'button',
            {
              className: 'row',
              onclick: () => goTo({ p: 'paper', r: job.id, n: file.name, from: view }),
            },
            file.title,
          ),
        ),
      ),
    el(
      'li',
      {},
      el(
        'button',
        { className: 'row', onclick: () => goTo({ p: 'paper', r: job.id, from: view }) },
        'My words',
      ),
    ),
    el(
      'li',
      {},
      el(
        'button',
        {
          className: 'row',
          onclick: () => goTo({ p: 'paper', r: job.id, n: 'pantry', from: view }),
        },
        'My pantry',
      ),
    ),
    papers.lessons.length > 0 &&
      el(
        'li',
        {},
        el(
          'button',
          {
            className: 'row',
            onclick: () => goTo({ p: 'paper', r: job.id, n: 'lessons', from: view }),
          },
          'How writers practise',
        ),
      ),
  ),
  papers.tips.length > 0 && [
    el('h3', {}, 'What others were asked'),
    el(
      'p',
      { className: 'links' },
      papers.tips.map((tip) => el('div', {}, externalLink(tip.t, tip.url))),
    ),
  ],
  el(
    'div',
    { className: 'go' },
    el('a', { className: 'btn', href: job.url, target: '_blank', rel: 'noopener' }, 'Original ad'),
    (state.track[job.id]?.stage || 0) < 2 &&
      el(
        'button',
        {
          id: 'sent',
          onclick: () =>
            updateAndFocus('n', () => {
              state.track[job.id] ??= trackEntry(job);
              setStage(job.id, 2);
            }),
        },
        'I sent it',
      ),
  ),
];

const CHANGED_ELSEWHERE = 'It changed somewhere else. I copy my text, then open it again.';

const showInside = (body, children) => body.replaceChildren(...children);

const showError = (body, error) =>
  showInside(body, [
    el(
      'p',
      { className: 'warn' },
      error.code === 409 ? CHANGED_ELSEWHERE : 'It did not work. I try again.',
    ),
  ]);

const showLessons = (body, papers) =>
  showInside(
    body,
    papers.lessons.map((lesson) =>
      el(
        'div',
        { className: 'need' },
        el('h3', {}, externalLink(lesson.who, lesson.url)),
        el('p', {}, lesson.how),
        el('p', { className: 'meta' }, lesson.cost),
      ),
    ),
  );

/* a word I took home: where I met it, why I took it, where I used it */
const pantryJar = (entry, throwAway) =>
  el(
    'div',
    { className: 'need jar' },
    el(
      'div',
      { className: 'do' },
      el('h3', {}, entry.word),
      entry.used.length > 1 && el('span', { className: 'tag' }, 'Eaten'),
      el(
        'button',
        { 'aria-label': `I throw “${entry.word}” away`, onclick: throwAway },
        icon('cross'),
      ),
    ),
    entry.hole && entry.hole !== entry.word && el('p', { className: 'meta' }, entry.hole),
    entry.why && el('p', {}, entry.why),
    entry.met &&
      el(
        'p',
        { className: 'said' },
        entry.met.text,
        ' ',
        externalLink(entry.met.who, entry.met.url),
      ),
    entry.used.map((sentence) => el('p', { className: 'mine' }, sentence)),
  );

const showPantry = (body, papers) => {
  const load = (change) =>
    callApi('/api/pantry', change)
      .then(show)
      .catch((error) => showError(body, error));
  const show = (entries) => {
    papers.pantry = entries;
    showInside(
      body,
      entries.length
        ? entries.map((entry) => pantryJar(entry, () => load({ word: entry.word, drop: 1 })))
        : [el('p', {}, 'Empty. The words I take home come here.')],
    );
  };
  load();
};

const showMyWords = (body) =>
  callApi('/api/words')
    .then((parts) =>
      showInside(
        body,
        parts.length
          ? parts.map((part) =>
              el(
                'div',
                { className: 'need' },
                el('p', { className: 'meta' }, `${part.ask} ${part.at.slice(0, 10)}`),
                el('p', { className: 'text' }, part.text),
              ),
            )
          : [el('p', {}, 'Nothing yet. What I write in a letter comes here.')],
      ),
    )
    .catch((error) => showError(body, error));

/* the paper as it will look; `content.mark` says which version I am holding */
const readPaper = (body, papers, file, content) => {
  const document = el('div', { className: 'doc' });
  document.innerHTML = content.html;
  showInside(body, [
    el(
      'div',
      { className: 'go', style: 'margin:0 0 18px' },
      el(
        'button',
        { id: 'edit', onclick: () => editPaper(body, papers, file, content) },
        'I change it',
      ),
      pdfButton(papers, file.name, 'pdf'),
    ),
    document,
  ]);
};

const editPaper = (body, papers, file, content) => {
  const key = draftKey(papers.dir, file.name),
    status = el('p', { className: 'warn', role: 'status' }),
    field = el('textarea', {
      className: 'long',
      lang: 'en-NZ',
      spellcheck: true,
      'aria-label': file.title,
      value: readDraft(key) ?? content.text,
      oninput: () => storeDraft(key, field.value),
    });
  const save = async () => {
    const text = field.value;
    try {
      const saved = await callApi('/api/paper', {
        dir: papers.dir,
        name: file.name,
        text,
        mark: content.mark,
      });
      storeDraft(key, null);
      readPaper(body, papers, file, { text, ...saved });
    } catch (error) {
      status.textContent = error.code === 409 ? CHANGED_ELSEWHERE : 'Not saved. I try again.';
    }
  };
  const leave = () => {
    storeDraft(key, null);
    readPaper(body, papers, file, content);
  };
  showInside(body, [
    field,
    status,
    el(
      'div',
      { className: 'go' },
      el('button', { id: 'save', className: 'main', onclick: save }, 'Save'),
      el('button', { onclick: leave }, 'Leave it as it was'),
    ),
  ]);
  field.focus({ preventScroll: true });
};

/* opens to read, or to edit when I left something unsaved */
const showPaper = (body, papers, file) =>
  callApi(`/api/paper?dir=${encodeURIComponent(papers.dir)}&name=${encodeURIComponent(file.name)}`)
    .then((content) => {
      const draft = readDraft(draftKey(papers.dir, file.name)),
        open = draft !== null && draft !== content.text ? editPaper : readPaper;
      open(body, papers, file, content);
    })
    .catch((error) => showError(body, error));

const paperPage = () => {
  const job = JOBS.find((job) => job.id === view.r),
    papers = job && papersFor(job);
  if (!papers) return job ? casePage() : weekPage();
  const file = papers.papers.find((file) => file.name === view.n),
    body = el('div'),
    [title, show] = file
      ? [file.title, showPaper]
      : { lessons: ['How writers practise', showLessons], pantry: ['My pantry', showPantry] }[
          view.n
        ] || ['My words', showMyWords];
  show(body, papers, file);
  return [
    backButton(view.from?.p === 'chase' ? job.en : 'My case', {
      p: 'chase',
      r: job.id,
      from: view.from?.from,
    }),
    el('article', { className: 'panel in' }, el('h2', {}, title), body),
  ];
};
