const mentorPanel = () => {
  const next = nextQuestion(),
    jobs = jobsOnMyList(),
    heading = el('h2', {}, 'Your mentor asks'),
    homeButton = el('button', { onclick: () => goTo({ p: 'home' }) }, 'Cornucopia'),
    panel = (...children) => el('article', { className: 'panel in', id: 'one' }, heading, children);
  if (next) {
    const all = next.cos.every((company) => state.heart.includes(company));
    return panel(
      el('h3', {}, next.need.quote || next.need.what),
      el(
        'p',
        { className: 'meta' },
        next.companies === 1
          ? `${next.need.firm} wants this`
          : `${next.companies} companies ${all ? 'you stepped forward for' : 'on your list'} want this`,
      ),
      el(
        'button',
        {
          id: 'answer',
          className: 'big',
          onclick: () => goTo({ p: 'ask', n: next.need.id, from: { p: 'me' } }),
        },
        'Answer',
      ),
    );
  }
  if (!state.heart.length && !Object.keys(state.track).length)
    return panel(el('p', {}, 'You have picked nothing. Pick something. Then we talk.'), homeButton);
  if (allNeeds().length) return panel(el('p', {}, 'Nothing new to ask. Go.'));
  const tracked = jobs.filter((job) => state.track[job.id]);
  return panel(
    el(
      'p',
      {},
      jobs.some((job) => job.needs || job.need?.length)
        ? 'Nothing to ask from these. Bring me another.'
        : 'None of your ads has been read here yet. Bring me what one asks for.',
    ),
    tracked.length
      ? el(
          'ul',
          { className: 'rows' },
          tracked.map((job) =>
            el(
              'li',
              {},
              el(
                'button',
                {
                  className: 'row',
                  onclick: () => goTo({ p: 'role', r: job.id, from: { p: 'me' }, paste: 1 }),
                },
                job.en,
                el('small', {}, job.c.name),
              ),
            ),
          ),
        )
      : homeButton,
  );
};

const scarList = () => {
  const cards = newestCards();
  return (
    cards.length > 0 &&
    el(
      'article',
      { className: 'panel in' },
      el('h2', {}, 'My scars'),
      el(
        'ul',
        { className: 'rows' },
        cards.map(([key, card]) =>
          el(
            'li',
            {},
            el(
              'button',
              { className: 'row', onclick: () => goTo({ p: 'card', k: key, from: { p: 'me' } }) },
              shorten(card.did),
              card.result && el('small', {}, card.result),
            ),
          ),
        ),
      ),
    )
  );
};

const askPage = () => {
  const need = findNeed(view.n),
    from = view.from || { p: 'me' };
  if (!need) return mePage();
  const cardBefore = cardFor(need.id),
    cardKey = cardBefore?.[0],
    stepIndex = cardBefore ? cardBefore[1].raw.length : 0;
  if (stepIndex > 2) return cardPage(cardKey);
  const isClosest = !stepIndex && view.near,
    question = isClosest
      ? 'Then the closest you came. Work, school, home. Anywhere.'
      : [
          'When did you last do this? Tell me what happened.',
          'And you? What did you do?',
          'What was different after?',
        ][stepIndex],
    id = `a-${need.id}-${stepIndex}${isClosest ? 'n' : ''}`,
    field = textArea(id, question, stepIndex ? 1000 : 3000),
    companiesAsking = () =>
      new Set(
        allNeeds()
          .filter((other) => needKey(other) === needKey(need))
          .map((other) => other.co),
      ).size;
  const keepAnswer = (answer) => {
    const raw = [...(cardBefore?.[1].raw || []), { q: question, a: answer }];
    delete typedText[id];
    if (!stepIndex) {
      const key = 'k-' + Date.now();
      state.cards[key] = {
        group: need.group,
        did: answer,
        how: '',
        result: null,
        needs: [need.id],
        raw,
        at: TODAY,
      };
      delete state.asks[needKey(need)];
      saveState();
      return goTo({ ...view, near: 0 });
    }
    if (stepIndex === 1) {
      updateCard(cardKey, { how: answer, raw });
      return goTo({ ...view });
    }
    updateCard(cardKey, { result: answer || null, raw });
    goTo({ p: 'card', k: cardKey, from });
  };
  const putOff = (answerState, then) => {
    state.asks[needKey(need)] = { s: answerState, at: TODAY, n: companiesAsking() };
    saveState();
    then();
  };
  const nextButton = enableWhenFilled(
    field,
    el(
      'button',
      { id: 'ok', className: 'main', onclick: () => keepAnswer(field.value.trim()) },
      stepIndex === 2 ? 'Keep this scar' : 'Next',
    ),
  );
  return [
    backButton(backLabel(from), from),
    el(
      'article',
      { className: 'panel in' },
      needQuote(need),
      el('h2', { className: 'ask' }, question),
      field,
      el(
        'div',
        { className: 'go' },
        nextButton,
        isClosest
          ? el('button', { onclick: () => putOff('none', () => goTo(from)) }, 'I have nothing')
          : stepIndex === 0
            ? [
                el('button', { onclick: () => goTo({ ...view, near: 1 }) }, 'Nothing yet'),
                el(
                  'button',
                  {
                    onclick: () =>
                      putOff('later', () => {
                        const next = nextQuestion();
                        goTo(next ? { p: 'ask', n: next.need.id, from } : { p: 'me' });
                      }),
                  },
                  'Ask me another',
                ),
              ]
            : el(
                'button',
                { onclick: () => keepAnswer('') },
                stepIndex === 1 ? 'Skip' : 'I don’t know',
              ),
      ),
    ),
  ];
};

const cardPage = (cardKey) => {
  cardKey = typeof cardKey === 'string' ? cardKey : view.k;
  const card = state.cards[cardKey],
    from = view.from || { p: 'me' };
  if (!card) return mePage();
  if (view.edit) {
    const fields = [
        ['did', 'What happened', 3000],
        ['how', 'How', 1000],
        ['result', 'What changed', 1000],
      ],
      inputs = fields.map(([field, label, max]) =>
        textArea(`e-${cardKey}-${field}`, label, max, card[field] || ''),
      ),
      done = () => {
        fields.forEach(([field]) => delete typedText[`e-${cardKey}-${field}`]);
        goTo({ p: 'card', k: cardKey, from });
      };
    return [
      backButton('My scar', { p: 'card', k: cardKey, from }),
      el(
        'article',
        { className: 'panel in' },
        el('h2', {}, 'Change'),
        fields.map(([, label], index) => [el('h3', {}, label), inputs[index]]),
        el(
          'div',
          { className: 'go' },
          enableWhenFilled(
            inputs[0],
            el(
              'button',
              {
                id: 'ok',
                className: 'main',
                onclick: () => {
                  updateCard(cardKey, {
                    did: inputs[0].value.trim(),
                    how: inputs[1].value.trim(),
                    result: inputs[2].value.trim() || null,
                  });
                  done();
                },
              },
              'Save',
            ),
          ),
        ),
      ),
    ];
  }
  const used = card.needs.map((id) => ({ n: findNeed(id), id })).filter((use) => use.n),
    edit = () => goTo({ p: 'card', k: cardKey, from, edit: 1 });
  return [
    backButton(backLabel(from), from),
    el(
      'article',
      { className: 'panel in' },
      el('h2', { className: 'text' }, card.did),
      el('h3', {}, 'How'),
      card.how ? el('p', { className: 'text' }, card.how) : el('button', { onclick: edit }, 'Add'),
      el('h3', {}, 'What changed'),
      card.result
        ? el('p', { className: 'text' }, card.result)
        : [el('p', {}, 'Not known'), el('button', { onclick: edit }, 'Add')],
      el('h3', {}, 'Used for'),
      used.length
        ? el(
            'ul',
            { className: 'rows' },
            used.map(({ n: need }) => {
              const job = JOBS.find((job) => job.id === need.job),
                isStillOpen = job && isOpen(job),
                source = el('small', {}, [need.what, need.firm].filter(Boolean).join(' · '));
              return el(
                'li',
                {},
                isStillOpen
                  ? el(
                      'button',
                      {
                        className: 'row',
                        onclick: () =>
                          goTo({ p: 'role', r: need.job, from: { p: 'card', k: cardKey, from } }),
                      },
                      need.title,
                      source,
                    )
                  : el('div', { style: 'padding:13px 0' }, need.title, source, 'Closed'),
              );
            }),
          )
        : el('p', {}, 'No job yet. It waits.'),
      el(
        'div',
        { className: 'go' },
        el('button', { id: 'change', onclick: edit }, 'Change'),
        el(
          'button',
          {
            id: 'del',
            onclick: () => {
              if (!view.del) {
                view = { ...view, del: 1 };
                return updateAndFocus('del', () => {});
              }
              delete state.cards[cardKey];
              saveState();
              goTo(from.p === 'card' ? { p: 'me' } : from);
            },
          },
          view.del ? 'Gone for good?' : 'Delete',
        ),
      ),
    ),
  ];
};
