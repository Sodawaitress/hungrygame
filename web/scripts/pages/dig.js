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

const siteColour = (site) => PLACES[myProfile.sites.indexOf(site) % 4][0];

const acornsFound = (site) => site.qs.filter((question) => question.text);

/* the places in my life, one layer each */
const groundLayers = () => {
  const open = (site) => {
    const unanswered = site.qs.findIndex((question) => !question.text);
    goTo({ p: 'dig', s: site.id, q: Math.max(0, unanswered) });
  };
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
            { style: `background:${siteColour(site)}`, onclick: () => open(site) },
            el('span', {}, site.name, el('small', {}, site.when)),
            el(
              'span',
              { className: 'got' },
              acornsFound(site).map(() => thingPicture('nut')),
            ),
          ),
        ),
      ),
    ),
  ];
};

const nextUnanswered = (site, from) => {
  for (let step = 1; step < site.qs.length; step++) {
    const index = (from + step) % site.qs.length;
    if (!site.qs[index].text) return index;
  }
  return -1;
};

const aboutSite = (site, questionIndex) =>
  el(
    'article',
    { className: 'panel in here', style: `background:${siteColour(site)}` },
    el('p', { className: 'name' }, site.name),
    el('p', {}, site.when),
    site.clue && el('p', { className: 'clue' }, site.clue),
    el(
      'div',
      { className: 'got' },
      site.qs.map(
        (question, index) =>
          question.text &&
          el(
            'button',
            {
              'aria-label': question.ask,
              'aria-current': index === questionIndex,
              onclick: () => goTo({ p: 'dig', s: site.id, q: index }),
            },
            thingPicture('nut'),
          ),
      ),
    ),
  );

const questionDesk = (site, questionIndex) => {
  const question = site.qs[questionIndex],
    key = draftKey('me', 'dig-' + question.id),
    status = el('span', { role: 'status' }),
    field = el('textarea', {
      id: 'dig',
      maxLength: 5000,
      'aria-label': question.ask,
      placeholder: 'Any language. It can be messy.',
      value: readDraft(key) ?? question.text ?? '',
      oninput: () => storeDraft(key, field.value),
    });
  const keep = async () => {
    const text = field.value.trim();
    keepButton.disabled = true;
    try {
      myProfile.acorns = await callApi('/api/dig', { id: question.id, text });
    } catch {
      keepButton.disabled = false;
      status.textContent = 'Not saved yet. I keep it here.';
      return;
    }
    storeDraft(key, null);
    question.text = text || null;
    for (const jobId in PAPERS) delete PAPERS[jobId]; // letters read the new acorn next time
    const next = nextUnanswered(site, questionIndex);
    goTo(text && next >= 0 ? { p: 'dig', s: site.id, q: next } : { p: 'dig' });
  };
  const askAnother = () => {
    const next = nextUnanswered(site, questionIndex);
    goTo({ p: 'dig', s: site.id, q: next >= 0 ? next : questionIndex + 1 });
  };
  const keepButton = el('button', { className: 'main', onclick: keep }, 'I keep it');
  if (!question.text) enableWhenFilled(field, keepButton);
  return el(
    'article',
    { className: 'panel in desk' },
    el('h2', {}, question.ask),
    field,
    el(
      'div',
      { className: 'do' },
      keepButton,
      site.qs.length > 1 && el('button', { onclick: askAnother }, 'Ask me another'),
      status,
    ),
  );
};

const digPage = () =>
  withProfile(() => {
    const site = myProfile.sites.find((other) => other.id === view.s);
    if (!site) return groundLayers();
    const questionIndex = (view.q || 0) % site.qs.length;
    return [
      backButton('What I am made of', { p: 'dig' }),
      el(
        'div',
        { className: 'place' },
        aboutSite(site, questionIndex),
        questionDesk(site, questionIndex),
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
