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

/* one paper: I read it, or I change it */
const paperPage = () => {
  const job = JOBS.find((job) => job.id === view.r),
    papers = job && papersFor(job);
  if (!papers) return job ? casePage() : weekPage();
  const file = papers.papers.find((file) => file.name === view.n),
    body = el('div'),
    showError = (error) =>
      body.replaceChildren(
        el(
          'p',
          { className: 'warn' },
          error.code === 409
            ? 'It changed somewhere else. I copy my text, then open it again.'
            : 'It did not work. I try again.',
        ),
      );
  const page = [
    backButton(view.from?.p === 'chase' ? job.en : 'My case', {
      p: 'chase',
      r: job.id,
      from: view.from?.from,
    }),
    el(
      'article',
      { className: 'panel in' },
      el(
        'h2',
        {},
        file
          ? file.title
          : view.n === 'lessons'
            ? 'How writers practise'
            : view.n === 'pantry'
              ? 'My pantry'
              : 'My words',
      ),
      body,
    ),
  ];
  if (view.n === 'lessons') {
    body.append(
      ...papers.lessons.map((lesson) =>
        el(
          'div',
          { className: 'need' },
          el('h3', {}, externalLink(lesson.who, lesson.url)),
          el('p', {}, lesson.how),
          el('p', { className: 'meta' }, lesson.cost),
        ),
      ),
    );
    return page;
  }
  if (view.n === 'pantry') {
    const showPantry = (words) => {
      papers.pantry = words;
      body.replaceChildren(
        ...(words.length
          ? words.map((word) =>
              el(
                'div',
                { className: 'need jar' },
                el(
                  'div',
                  { className: 'do' },
                  el('h3', {}, word.word),
                  word.used.length > 1 && el('span', { className: 'tag' }, 'Eaten'),
                  el(
                    'button',
                    {
                      'aria-label': `I throw “${word.word}” away`,
                      onclick: () =>
                        callApi('/api/pantry', { word: word.word, drop: 1 })
                          .then(showPantry)
                          .catch(showError),
                    },
                    icon('cross'),
                  ),
                ),
                word.hole && word.hole !== word.word && el('p', { className: 'meta' }, word.hole),
                word.why && el('p', {}, word.why),
                word.met &&
                  el(
                    'p',
                    { className: 'said' },
                    word.met.text,
                    ' ',
                    externalLink(word.met.who, word.met.url),
                  ),
                word.used.map((sentence) => el('p', { className: 'mine' }, sentence)),
              ),
            )
          : [el('p', {}, 'Empty. The words I take home come here.')]),
      );
    };
    callApi('/api/pantry').then(showPantry).catch(showError);
    return page;
  }
  if (!file) {
    callApi('/api/words')
      .then((parts) =>
        body.replaceChildren(
          ...(parts.length
            ? parts.map((part) =>
                el(
                  'div',
                  { className: 'need' },
                  el('p', { className: 'meta' }, `${part.ask} ${part.at.slice(0, 10)}`),
                  el('p', { className: 'text' }, part.text),
                ),
              )
            : [el('p', {}, 'Nothing yet. What I write in a letter comes here.')]),
        ),
      )
      .catch(showError);
    return page;
  }
  const key = draftKey(papers.dir, file.name),
    showPaper = (content) => {
      const document = el('div', { className: 'doc' });
      document.innerHTML = content.html;
      body.replaceChildren(
        el(
          'div',
          { className: 'go', style: 'margin:0 0 18px' },
          el('button', { id: 'edit', onclick: () => editPaper(content) }, 'I change it'),
          pdfButton(papers, file.name, 'pdf'),
        ),
        document,
      );
    };
  const editPaper = (content) => {
    const status = el('p', { className: 'warn', role: 'status' }),
      field = el('textarea', {
        className: 'long',
        lang: 'en-NZ',
        spellcheck: true,
        'aria-label': file.title,
        value: readDraft(key) ?? content.text,
      });
    field.oninput = () => storeDraft(key, field.value);
    body.replaceChildren(
      field,
      status,
      el(
        'div',
        { className: 'go' },
        el(
          'button',
          {
            id: 'save',
            className: 'main',
            onclick: async () => {
              try {
                const saved = await callApi('/api/paper', {
                  dir: papers.dir,
                  name: file.name,
                  text: field.value,
                  mark: content.mark,
                });
                storeDraft(key, null);
                showPaper({ text: field.value, ...saved });
              } catch (error) {
                status.textContent =
                  error.code === 409
                    ? 'It changed somewhere else. I copy my text, then open it again.'
                    : 'Not saved. I try again.';
              }
            },
          },
          'Save',
        ),
        el(
          'button',
          {
            onclick: () => {
              storeDraft(key, null);
              showPaper(content);
            },
          },
          'Leave it as it was',
        ),
      ),
    );
    field.focus({ preventScroll: true });
  };
  callApi(`/api/paper?dir=${encodeURIComponent(papers.dir)}&name=${encodeURIComponent(file.name)}`)
    .then((content) =>
      readDraft(key) !== null && readDraft(key) !== content.text
        ? editPaper(content)
        : showPaper(content),
    )
    .catch(showError);
  return page;
};
