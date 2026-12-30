const reducedMotion = matchMedia('(prefers-reduced-motion:reduce)');

const deckPage = () => {
  const queue = companyQueue(),
    waiting = likedCompanies(),
    isRoundTwo = waiting.length > 0 && (!queue.length || cardsSinceLiked >= 3),
    pile = isRoundTwo ? [waiting[0], queue[0] || waiting[1]].filter(Boolean) : queue;
  if (!pile.length) {
    const plate = el('div', { style: 'width:190px;margin:0 auto 18px' });
    plate.innerHTML = `<svg viewBox="0 0 300 300" aria-hidden="true">${EMPTY_PLATE}</svg>`;
    return [
      backButton(PLATES[mode] || 'Combo', { p: 'home' }, mode),
      el(
        'div',
        { className: 'panel in', style: 'text-align:center' },
        plate,
        el(
          'h2',
          {},
          wording(
            'Nothing left. I fought them or I ran.',
            'Nothing left. I took it all or killed it.',
          ),
        ),
        el('button', { className: 'big', onclick: () => goTo({ p: 'home' }) }, 'I go back'),
        el(
          'button',
          {
            className: 'more',
            onclick: () => {
              state.pass = [];
              saveState();
              render();
            },
          },
          wording('Go back to the ones I ran from', 'Bring back the dead'),
        ),
      ),
    ];
  }
  const company = pile[0],
    job = bestJob(company),
    yesStamp = el(
      'span',
      { className: 'stamp yes' },
      isRoundTwo ? 'Go deep' : wording('Fight', 'Volunteer'),
    ),
    noStamp = el('span', { className: 'stamp no' }, isRoundTwo ? 'Later' : wording('Run', 'Dead'));
  const act = (yes) => {
    cardsSinceLiked = isRoundTwo ? 0 : cardsSinceLiked + 1;
    if (isRoundTwo) {
      if (yes) return superLike(job);
      state.later = { ...state.later, [company.id]: TODAY };
      saveState();
      return goTo({ p: 'deck' });
    }
    if (yes) state.later = { ...state.later, [company.id]: TODAY };
    toggleInList(yes ? 'heart' : 'pass', company.id);
    yes ? goTo({ p: 'co', c: company.id, liked: 1 }) : goTo({ p: 'deck', no: company.id });
  };
  const card = el(
    'article',
    { className: 'card swipe' },
    (GAME_ON
      ? (...extras) =>
          monsterCard(
            company,
            job,
            ...extras,
            el('span', { className: 'tag lv' }, levelOf(job) ? `Lv ${levelOf(job)}` : 'Lv ?'),
          )
      : (...extras) => scenePicture(company.scene, ...extras))(
      urgency(job) < 2 &&
        el(
          'span',
          { className: 'tag' + (urgency(job) === 0 ? ' hot' : '') },
          urgency(job) === 0 ? closesText(daysLeft(job)) : 'New',
        ),
    ),
    yesStamp,
    noStamp,
    el(
      'div',
      { className: 'in' },
      el('h2', {}, company.say ? `“${company.say.line}”` : company.scout ? job.en : company.hook),
      el('p', { className: 'name' }, company.name),
      !GAME_ON && company.say && company.scout && el('p', {}, job.en),
      GAME_ON &&
        el(
          'p',
          { className: 'drop' },
          (company.say || !company.scout) && job.en + '. ',
          payText(job),
        ),
      el(
        'p',
        { className: 'meta' },
        company.scout
          ? [company.place, countOf(company.open, 'job')].filter(Boolean).join(' · ')
          : `${company.place} · ${countOf(company.open, 'job')} open${company.roles.some(isFresh) ? `, ${company.roles.filter(isFresh).length} new` : ''}`,
      ),
      mode !== 'combo' &&
        !company.scout &&
        el(
          'p',
          {},
          company.roles
            .filter((job) => isOpen(job) && fitsMode(job))
            .slice(0, 3)
            .map((job) => job.en)
            .join(', '),
        ),
      company.line ? el('p', {}, company.line) : isRoundTwo && whoTheyAre(company),
      company.warn &&
        el('p', { className: 'warn' }, 'They check citizenship. I know that before I go in.'),
      el(
        'p',
        { className: 'links' },
        company.site
          ? externalLink('Company website', company.site)
          : externalLink('Original ad', company.roles[0].url),
      ),
    ),
  );
  const throwCard = (side, yes) => {
    if (reducedMotion.matches) return act(yes);
    card.classList.add('gone');
    card.style.transform = `translateX(${side * 520}px) rotate(${side * 14}deg)`;
    card.style.opacity = 0;
    setTimeout(() => act(yes), 190);
  };
  let startX = null,
    startY,
    moved = 0,
    dragging = false;
  const reset = () => {
    startX = null;
    card.style.transform = '';
    yesStamp.style.opacity = noStamp.style.opacity = 0;
  };
  card.onpointerdown = (event) => {
    if (event.button) return;
    startX = event.clientX;
    startY = event.clientY;
    moved = 0;
    dragging = false;
  };
  card.onpointermove = (event) => {
    if (startX === null) return;
    moved = event.clientX - startX;
    if (!dragging && Math.abs(moved) > 8 && Math.abs(moved) > Math.abs(event.clientY - startY)) {
      dragging = true;
      card.setPointerCapture(event.pointerId);
    }
    if (dragging) {
      card.style.transform = `translateX(${moved}px) rotate(${moved / 28}deg)`;
      yesStamp.style.opacity = Math.min(1, Math.max(0, moved / 90));
      noStamp.style.opacity = Math.min(1, Math.max(0, -moved / 90));
    }
  };
  card.onpointerup = () => {
    if (dragging && Math.abs(moved) > 95) {
      startX = null;
      throwCard(Math.sign(moved), moved > 0);
    } else reset();
  };
  card.onpointercancel = reset;
  return [
    backButton(PLATES[mode] || 'Combo', { p: 'home' }, mode),
    el(
      'div',
      { className: 'pile' },
      pile[1] && el('i', { style: `background:${SCENES[pile[1].scene][0]}` }),
      card,
    ),
    el(
      'p',
      { className: 'meta', style: 'text-align:center;margin:0 0 10px' },
      isRoundTwo
        ? 'Round two'
        : hasNewJob(company)
          ? `${queue.filter((extras) => hasNewJob(extras)).length} new to go`
          : `${queue.filter((company) => !hasNewJob(company)).length} from before`,
    ),
    ...(isRoundTwo
      ? [
          el(
            'div',
            { className: 'acts' },
            el('button', { id: 'b-no', onclick: () => act(false) }, 'Later'),
            el(
              'button',
              { id: 'b-yes', className: 'main', onclick: () => act(true) },
              icon('star'),
              'Go deep',
            ),
          ),
        ]
      : [
          el(
            'div',
            { className: 'acts' },
            el(
              'button',
              { id: 'b-no', onclick: () => act(false) },
              icon('cross'),
              wording('Run', 'Kill it'),
            ),
            el(
              'button',
              { id: 'b-yes', className: 'main', onclick: () => act(true) },
              icon('heart'),
              wording('Fight it', 'I volunteer'),
            ),
            superLikeButton('b-super', job),
          ),
        ]),
    view.no &&
      reasonPicker(
        view.no,
        `${DATA.companies.find((company) => company.id === view.no)?.name}${wording('. I ran. Why?', ' is dead. I did that. Why?')}`,
      ),
  ];
};
