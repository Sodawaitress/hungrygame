const render = () => {
  document.title = pageTitle();
  document.body.dataset.p = view.p;
  document.body.dataset.s = view.step || '';
  $('n').textContent = state.have.length || '';
  for (const [tab, pages] of Object.entries({
    home: ['home', 'deck', 'co', 'role'],
    week: ['week', 'chase', 'paper'],
    me: ['me', 'build', 'ask', 'card', 'write', 'dig', 'intro', 'out'],
    market: ['market'],
  }))
    $('t-' + tab).setAttribute('aria-current', pages.includes(view.p));
  $('m').replaceChildren(
    ...{
      home: homePage,
      deck: deckPage,
      co: companyPage,
      role: jobPage,
      chase: casePage,
      paper: paperPage,
      me: mePage,
      week: weekPage,
      market: marketPage,
      build: projectPage,
      ask: askPage,
      card: cardPage,
      write: writePage,
      dig: digPage,
      intro: meetMePage,
      out: outsidePage,
    }
      [view.p]()
      .filter(Boolean),
  );
};

$('t-home').onclick = () => goTo({ p: 'home' });

$('t-week').onclick = () => goTo({ p: 'week' });

$('t-me').onclick = () => goTo({ p: 'me' });

$('t-market').onclick = () => goTo({ p: 'market' });

if (daysSince(DATA.day) > 2) {
  $('old').hidden = false;
  $('old').textContent =
    `Nobody has updated this page since ${shortDate(DATA.day)}. Some of these jobs may be gone.`;
}

saveState();

history.scrollRestoration = 'manual';

addEventListener('popstate', (event) => openAddress(event.state));

openAddress(history.state);
