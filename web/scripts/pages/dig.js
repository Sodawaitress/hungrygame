/* my own ground, newest on top. One small question at a time; what I find stays as an acorn and lies on the ground of every letter */
let myProfile = null;

const withProfile = (show) => {
  if (myProfile) return show();
  callApi('/api/me')
    .then((profile) => {
      myProfile = profile;
      if (['dig', 'intro'].includes(view.p)) render();
    })
    .catch(() => {});
  return [
    backButton('Tribute', { p: 'me' }),
    el('article', { className: 'panel in' }, el('p', {}, '…')),
  ];
};

const digPage = () =>
  withProfile(() => {
    const site = myProfile.sites.find((other) => other.id === view.s),
      siteIndex = myProfile.sites.indexOf(site),
      colourOf = (site) => PLACES[myProfile.sites.indexOf(site) % 4][0];
    if (!site)
      return [
        backButton('Tribute', { p: 'me' }),
        el(
          'article',
          { className: 'panel' },
          el('div', { className: 'in' }, el('h2', {}, 'What I am made of')),
          el(
            'div',
            { className: 'layers' },
            myProfile.sites.map((site) =>
              el(
                'button',
                {
                  style: `background:${colourOf(site)}`,
                  onclick: () => {
                    const question = site.qs.findIndex((question) => !question.text);
                    goTo({ p: 'dig', s: site.id, q: Math.max(0, question) });
                  },
                },
                el('span', {}, site.name, el('small', {}, site.when)),
                el(
                  'span',
                  { className: 'got' },
                  site.qs.filter((question) => question.text).map(() => thingPicture('nut')),
                ),
              ),
            ),
          ),
        ),
      ];
    const questionIndex = (view.q || 0) % site.qs.length,
      question = site.qs[questionIndex],
      key = draftKey('me', 'dig-' + question.id),
      field = el('textarea', {
        id: 'dig',
        maxLength: 5000,
        'aria-label': question.ask,
        placeholder: 'Any language. It can be messy.',
        value: readDraft(key) ?? question.text ?? '',
        oninput: () => storeDraft(key, field.value),
      }),
      status = el('span', { role: 'status' }),
      nextUnanswered = (from) => {
        for (let step = 1; step < site.qs.length; step++) {
          const index = (from + step) % site.qs.length;
          if (!site.qs[index].text) return index;
        }
        return -1;
      };
    const keepIt = el(
      'button',
      {
        className: 'main',
        onclick: async () => {
          const text = field.value.trim();
          keepIt.disabled = true;
          try {
            myProfile.acorns = await callApi('/api/dig', { id: question.id, text: text });
          } catch {
            keepIt.disabled = false;
            status.textContent = 'Not saved yet. I keep it here.';
            return;
          }
          storeDraft(key, null);
          question.text = text || null;
          for (const index in PAPERS) delete PAPERS[index];
          const index = nextUnanswered(questionIndex);
          goTo(text && index >= 0 ? { p: 'dig', s: site.id, q: index } : { p: 'dig' });
        },
      },
      'I keep it',
    );
    if (!question.text) {
      field.addEventListener('input', () => {
        keepIt.disabled = !field.value.trim();
      });
      keepIt.disabled = !field.value.trim();
    }
    return [
      backButton('What I am made of', { p: 'dig' }),
      el(
        'div',
        { className: 'place' },
        el(
          'article',
          { className: 'panel in here', style: `background:${colourOf(site)}` },
          el('p', { className: 'name' }, site.name),
          el('p', {}, site.when),
          site.clue && el('p', { className: 'clue' }, site.clue),
          el(
            'div',
            { className: 'got' },
            site.qs.map(
              (other, from) =>
                other.text &&
                el(
                  'button',
                  {
                    'aria-label': other.ask,
                    'aria-current': from === questionIndex,
                    onclick: () => goTo({ p: 'dig', s: site.id, q: from }),
                  },
                  thingPicture('nut'),
                ),
            ),
          ),
        ),
        el(
          'article',
          { className: 'panel in desk' },
          el('h2', {}, question.ask),
          field,
          el(
            'div',
            { className: 'do' },
            keepIt,
            site.qs.length > 1 &&
              el(
                'button',
                {
                  onclick: () => {
                    const index = nextUnanswered(questionIndex);
                    goTo({ p: 'dig', s: site.id, q: index >= 0 ? index : questionIndex + 1 });
                  },
                },
                'Ask me another',
              ),
            status,
          ),
        ),
      ),
    ];
  });

/* a few lines that introduce me, like a dating profile: I answer the ones I like */
const meetMePage = () =>
  withProfile(() => {
    const part = myProfile.parts.find((part) => part.id === view.at);
    if (part) return placePage(myProfile, part, { p: 'intro' }, 'Meet me');
    for (const part of myProfile.parts)
      if (readDraft(draftKey('me', part.id)) !== null)
        savePart(myProfile, part, myText(myProfile, part), () => {});
    return [
      backButton('Tribute', { p: 'me' }),
      el(
        'article',
        { className: 'panel in' },
        el('h2', {}, 'Meet me'),
        el(
          'div',
          { className: 'profile' },
          [...myProfile.parts]
            .sort(
              (one, other) => !!myText(myProfile, other).trim() - !!myText(myProfile, one).trim(),
            )
            .map((part) => {
              const text = myText(myProfile, part).trim();
              return el(
                'button',
                {
                  className: text ? 'been' : '',
                  style: text ? `background:${PLACES[myProfile.parts.indexOf(part) % 4][0]}` : '',
                  onclick: () => goTo({ p: 'intro', at: part.id }),
                },
                el('small', {}, part.ask),
                text && el('span', {}, text),
              );
            }),
        ),
      ),
    ];
  });
