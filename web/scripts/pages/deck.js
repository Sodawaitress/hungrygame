const reducedMotion = matchMedia('(prefers-reduced-motion:reduce)');

const backToPlates = () => backButton(PLATES[mode] || 'Combo', { p: 'home' }, mode);

const emptyDeck = () => {
  const plate = el('div', { style: 'width:190px;margin:0 auto 18px' });
  plate.innerHTML = `<svg viewBox="0 0 300 300" aria-hidden="true">${EMPTY_PLATE}</svg>`;
  const bringBack = () => {
    state.pass = [];
    saveState();
    render();
  };
  return [
    backToPlates(),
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
        { className: 'more', onclick: bringBack },
        wording('Go back to the ones I ran from', 'Bring back the dead'),
      ),
    ),
  ];
};

/* yes or no to the card on top. In round two it is a company I liked before: go deep, or later */
const decide = (company, job, isRoundTwo, yes) => {
  cardsSinceLiked = isRoundTwo ? 0 : cardsSinceLiked + 1;
  if (isRoundTwo && yes) return superLike(job);
  if (isRoundTwo || yes) state.later = { ...state.later, [company.id]: TODAY };
  if (isRoundTwo) {
    saveState();
    return goTo({ p: 'deck' });
  }
  toggleInList(yes ? 'heart' : 'pass', company.id);
  goTo(yes ? { p: 'co', c: company.id, liked: 1 } : { p: 'deck', no: company.id });
};

const cardPicture = (company, job) => {
  const soon = urgency(job),
    urgencyTag =
      soon < 2 &&
      el(
        'span',
        { className: 'tag' + (soon === 0 ? ' hot' : '') },
        soon === 0 ? closesText(daysLeft(job)) : 'New',
      );
  if (!GAME_ON) return scenePicture(company.scene, urgencyTag);
  const level = levelOf(job);
  return monsterCard(
    company,
    job,
    urgencyTag,
    el('span', { className: 'tag lv' }, level ? `Lv ${level}` : 'Lv ?'),
  );
};

const placeAndJobs = (company) => {
  const jobs = countOf(company.open, 'job'),
    fresh = company.roles.filter(isFresh).length;
  return company.scout
    ? [company.place, jobs].filter(Boolean).join(' · ')
    : `${company.place} · ${jobs} open${fresh ? `, ${fresh} new` : ''}`;
};

const cardWords = (company, job, isRoundTwo) =>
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
    el('p', { className: 'meta' }, placeAndJobs(company)),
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
  );

/* the card follows my finger; far enough and it flies off, `whenThrown` gets yes or no */
const makeSwipeable = (card, yesStamp, noStamp, whenThrown) => {
  let startX = null,
    startY,
    moved = 0,
    dragging = false;
  const throwCard = (side) => {
    if (reducedMotion.matches) return whenThrown(side > 0);
    card.classList.add('gone');
    card.style.transform = `translateX(${side * 520}px) rotate(${side * 14}deg)`;
    card.style.opacity = 0;
    setTimeout(() => whenThrown(side > 0), 190);
  };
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
      throwCard(Math.sign(moved));
    } else reset();
  };
  card.onpointercancel = reset;
};

const deckCard = (company, job, isRoundTwo, act) => {
  const yesText = isRoundTwo ? 'Go deep' : wording('Fight', 'Volunteer'),
    noText = isRoundTwo ? 'Later' : wording('Run', 'Dead'),
    yesStamp = el('span', { className: 'stamp yes' }, yesText),
    noStamp = el('span', { className: 'stamp no' }, noText),
    card = el(
      'article',
      { className: 'card swipe' },
      cardPicture(company, job),
      yesStamp,
      noStamp,
      cardWords(company, job, isRoundTwo),
    );
  makeSwipeable(card, yesStamp, noStamp, act);
  return card;
};

const deckButtons = (job, isRoundTwo, act) => {
  const no = (...inside) => el('button', { id: 'b-no', onclick: () => act(false) }, ...inside),
    yes = (...inside) =>
      el('button', { id: 'b-yes', className: 'main', onclick: () => act(true) }, ...inside);
  return el(
    'div',
    { className: 'acts' },
    isRoundTwo
      ? [no('Later'), yes(icon('star'), 'Go deep')]
      : [
          no(icon('cross'), wording('Run', 'Kill it')),
          yes(icon('heart'), wording('Fight it', 'I volunteer')),
          superLikeButton('b-super', job),
        ],
  );
};

const howManyLeft = (queue, company) => {
  const fresh = queue.filter((company) => hasNewJob(company)).length;
  return hasNewJob(company) ? `${fresh} new to go` : `${queue.length - fresh} from before`;
};

const whyNotPicker = (companyId) => {
  const name = DATA.companies.find((company) => company.id === companyId)?.name;
  return reasonPicker(
    companyId,
    `${name}${wording('. I ran. Why?', ' is dead. I did that. Why?')}`,
  );
};

const deckPage = () => {
  const queue = companyQueue(),
    waiting = likedCompanies(),
    isRoundTwo = waiting.length > 0 && (!queue.length || cardsSinceLiked >= 3),
    [company, next] = isRoundTwo ? [waiting[0], queue[0] || waiting[1]] : queue;
  if (!company) return emptyDeck();
  const job = bestJob(company),
    act = (yes) => decide(company, job, isRoundTwo, yes);
  return [
    backToPlates(),
    el(
      'div',
      { className: 'pile' },
      next && el('i', { style: `background:${SCENES[next.scene][0]}` }),
      deckCard(company, job, isRoundTwo, act),
    ),
    el(
      'p',
      { className: 'meta', style: 'text-align:center;margin:0 0 10px' },
      isRoundTwo ? 'Round two' : howManyLeft(queue, company),
    ),
    deckButtons(job, isRoundTwo, act),
    view.no && whyNotPicker(view.no),
  ];
};
