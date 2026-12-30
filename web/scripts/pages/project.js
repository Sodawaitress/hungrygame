const projectFor = (job) => DATA.projects.find((project) => job.want.includes(project.tag));

const stepsDone = (project) => (state.built[project.id] || []).length;

const pairList = (rows) =>
  el(
    'ul',
    { className: 'pair' },
    rows.map(([name, text]) => el('li', {}, el('b', {}, name), el('small', {}, text))),
  );

const projectPage = () => {
  const project = DATA.projects.find((project) => project.id === view.b),
    stepsDone = state.built[project.id] || [],
    from = view.from;
  return [
    backButton(from?.p === 'role' ? 'Job' : 'Tribute', from || { p: 'me' }),
    el(
      'article',
      { className: 'panel in' },
      el('h2', {}, project.title),
      el('p', {}, project.lead),
      el('img', { className: 'shot', src: project.pic, alt: project.alt, width: 760, height: 420 }),
      el('p', { className: 'meta' }, 'It works. This is it running.'),
      el('h3', {}, project.asks.title),
      pairList(project.asks.rows),
      el('h3', {}, 'The design: three rules'),
      el(
        'ul',
        {},
        project.rules.map((text) => el('li', {}, text)),
      ),
      el('h3', {}, `The design: ${project.tables.length} tables`),
      pairList(project.tables),
      el('h3', {}, 'How to build it'),
      el(
        'p',
        { className: 'meta', role: 'status' },
        stepsDone.length === project.steps.length
          ? 'Done. All of it. The link goes in my CV.'
          : `${stepsDone.length} of ${project.steps.length} done. One at a time.`,
      ),
      el(
        'ol',
        { className: 'todo' },
        project.steps.map(([text, how, doneWhen], index) =>
          el(
            'li',
            {},
            el('b', {}, `${index + 1}. ${text}`),
            el('p', {}, how),
            el('p', { className: 'meta' }, 'Done when: ' + doneWhen),
            el(
              'button',
              {
                id: 's' + index,
                'aria-pressed': String(stepsDone.includes(index)),
                onclick: () => {
                  state.built[project.id] = stepsDone.includes(index)
                    ? stepsDone.filter((other) => other !== index)
                    : [...stepsDone, index];
                  saveState();
                  const scroll = scrollY;
                  render();
                  scrollTo(0, scroll);
                  $('s' + index).focus({ preventScroll: true });
                },
              },
              stepsDone.includes(index) ? 'Done' : 'Mark as done',
            ),
          ),
        ),
      ),
      el('h3', {}, 'The hard part'),
      el('p', {}, 'Step 3 breaks people. From the working version:'),
      el('pre', { tabIndex: 0 }, project.sample),
      el('h3', {}, 'They will ask'),
      el(
        'ul',
        {},
        project.explain.map((text) => el('li', {}, text)),
      ),
      el('p', { className: 'meta', style: 'margin-top:16px' }, project.note),
      el('p', { className: 'links' }, externalLink('See the working version', project.code)),
      el(
        'p',
        { className: 'meta' },
        'I write mine first. Then I compare. They will ask about every line, so I show the one I wrote.',
      ),
    ),
  ];
};
