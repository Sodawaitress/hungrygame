let typingTimer;

const writePage = () => {
  const job = JOBS.find((job) => job.id === view.r),
    myNeed = findNeed(view.n),
    key = view.r + '|' + view.n,
    draft = state.drafts[key],
    from = view.from || { p: 'me' },
    title = job?.en || draft?.title || 'Job';
  if (!myNeed && !draft) return mePage();
  const need = myNeed?.quote || myNeed?.what || draft.need,
    company = job?.c.name || draft?.company || '',
    stepNumber =
      view.step ||
      (draft?.v?.[1] != null ? 4 : draft?.v?.[0] || Object.keys(state.drafts).length ? 2 : 1),
    goToStep = (step) => goTo({ ...view, step: step, seen: 0 }),
    needLine = el('p', { className: 'said' }, el('b', {}, need), company),
    saveDraft = (changes) => {
      state.drafts[key] = {
        title,
        company: company,
        need,
        v: [],
        at: TODAY,
        ...state.drafts[key],
        ...changes,
      };
      saveState();
    };
  const cards = newestCards().filter(([, card]) => card.needs.includes(view.n)),
    chosen = cards.find(([key]) => key === (view.card || draft?.card)) || cards[0];
  if (stepNumber === 1) {
    const opening = 'At the bike shop ',
      sentences = [
        ['I showed every visitor how to use the gears before they rode off.', 1],
        [' People kept calling from the trail, so I drew the gears on a card. ', 0],
        ['After that the phone rang about once a week, not every day.', 2],
        [' ', 0],
        ['Your ad asks for someone who explains things clearly. That card is how I do it.', 3],
      ];
    return [
      backButton(title, from),
      el(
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
          ? [
              el('h3', { id: 'nowh', tabIndex: -1 }, 'Now'),
              el(
                'blockquote',
                {},
                opening,
                sentences.map(([text, mark]) =>
                  mark ? el('mark', {}, el('sup', {}, mark), ' ' + text) : text,
                ),
              ),
              el(
                'ol',
                { className: 'key' },
                ['What Ana did', 'What changed', 'What the ad asks for'].map((step, mark) =>
                  el('li', {}, el('b', {}, mark + 1), step),
                ),
              ),
              el(
                'button',
                { id: 'mine', className: 'big', onclick: () => goToStep(2) },
                'Write mine',
              ),
            ]
          : el(
              'button',
              {
                id: 'ok',
                className: 'big',
                onclick: () => {
                  view = { ...view, seen: 1 };
                  updateAndFocus('nowh', () => {});
                },
              },
              'Next',
            ),
      ),
    ];
  }
  if (!chosen && stepNumber < 4)
    return [
      backButton(title, from),
      el(
        'article',
        { className: 'panel in' },
        needLine,
        el('h2', {}, 'I have no scar for this yet.'),
        myNeed &&
          el(
            'button',
            { className: 'big', onclick: () => goTo({ p: 'ask', n: view.n, from }) },
            'Answer',
          ),
      ),
    ];
  const card = chosen?.[1],
    id = `w-${key}-${stepNumber}`;
  if (stepNumber === 2) {
    const field = textArea(id, 'My turn', 2000, draft?.v?.[0] || ''),
      saveFirst = () => {
        clearTimeout(typingTimer);
        if (field.value.trim())
          saveDraft({ card: chosen[0], v: [field.value.trim(), ...(draft?.v?.slice(1) || [])] });
      };
    field.addEventListener('input', () => {
      clearTimeout(typingTimer);
      typingTimer = setTimeout(saveFirst, 1000);
    });
    return [
      backButton(title, from),
      el(
        'div',
        { className: 'stack' },
        el(
          'article',
          { className: 'panel in' },
          needLine,
          cards.length > 1 &&
            el(
              'div',
              { className: 'chips', style: 'margin-bottom:14px' },
              cards.map(([key, card], index) =>
                el(
                  'button',
                  {
                    id: 'c' + index,
                    'aria-pressed': String(key === chosen[0]),
                    onclick: () => {
                      saveFirst();
                      view = { ...view, card: key };
                      updateAndFocus('c' + index, () => {});
                    },
                  },
                  shorten(card.did).slice(0, 32),
                ),
              ),
            ),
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
              el(
                'button',
                {
                  id: 'ok',
                  className: 'main',
                  onclick: () => {
                    saveFirst();
                    delete typedText[id];
                    goToStep(3);
                  },
                },
                'Done',
              ),
            ),
            el(
              'button',
              {
                onclick: () => {
                  saveFirst();
                  goToStep(1);
                },
              },
              'Example',
            ),
          ),
        ),
      ),
    ];
  }
  if (stepNumber === 3) {
    const question =
        draft.q || askBack(draft.v[0], card, { title, company: companyShortName(company), need }),
      field = textArea(id, question.q, 2000, draft.v[1] ?? draft.v[0]),
      finish = (text) => {
        saveDraft({ q: question, v: [draft.v[0], text] });
        delete typedText[id];
        goToStep(4);
      };
    return [
      backButton(title, from),
      el(
        'article',
        { className: 'panel in' },
        needLine,
        el('h2', { className: 'ask' }, question.q),
        ['number', 'much'].includes(question.k) &&
          (view.dunno
            ? el('p', { role: 'status', id: 'dk', tabIndex: -1 }, 'Then leave the number out.')
            : el(
                'p',
                {},
                el(
                  'button',
                  {
                    onclick: () => {
                      view = { ...view, dunno: 1 };
                      updateAndFocus('dk', () => {});
                    },
                  },
                  'I don’t know',
                ),
              )),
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
          el('button', { onclick: () => finish(draft.v[0]) }, 'Leave it as it is'),
        ),
      ),
    ];
  }
  const [first, second] = draft.v,
    isUnchanged = first === second,
    [firstMarks, secondMarks] = wordDiff(first, second),
    showMarks = (words, tag) =>
      el(
        'blockquote',
        {},
        words.map(([word, isChanged]) => [isChanged ? el(tag, {}, word) : word, ' ']),
      ),
    finalText = el('blockquote', { className: 'text', id: 'final' }, second);
  const copyButton = el(
    'button',
    {
      id: 'copy',
      onclick: async () => {
        try {
          await navigator.clipboard.writeText(second);
          copyButton.textContent = 'Copied';
        } catch {
          const target = $('final') || $('m').querySelector('.last blockquote'),
            selection = getSelection(),
            range = document.createRange();
          range.selectNodeContents(target);
          selection.removeAllRanges();
          selection.addRange(range);
          copyButton.textContent = 'Press copy';
        }
      },
    },
    'Copy',
  );
  return [
    backButton(title, from),
    needLine,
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
              finalText,
              el('p', { className: 'meta', style: 'margin-top:10px' }, 'Not a word changed.'),
            ]
          : showMarks(secondMarks, 'ins'),
      ),
    ),
    el(
      'div',
      { className: 'go' },
      copyButton,
      chosen && el('button', { onclick: () => goToStep(3) }, 'Change it'),
      el('button', { id: 'done', className: 'main', onclick: () => goTo(from) }, 'Back to the job'),
    ),
  ];
};
