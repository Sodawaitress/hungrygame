/* next to each thing the ad asks for */
const rejectedMatches = new Set();

const askedFor = (job) => {
  const needs = needsOf(job),
    mine = state.mine[job.id] || [],
    mineIds = new Set(mine.map((need) => need.id)),
    thisPage = () => ({ p: 'role', r: job.id, from: view.from });
  const needRow = (need) => {
    const card = cardFor(need.id),
      similar =
        need.group !== 'other' &&
        newestCards().find(
          ([key, card]) => card.group === need.group && !rejectedMatches.has(key + need.id),
        ),
      isFact = need.group === 'paper' || need.group === 'years',
      answer = el(
        'button',
        { id: 'q-' + need.id, onclick: () => goTo({ p: 'ask', n: need.id, from: thisPage() }) },
        'Answer',
      ),
      removeButton =
        mineIds.has(need.id) &&
        el(
          'button',
          {
            'aria-label': 'Remove ' + need.what,
            onclick: () =>
              updateAndFocus('paste', () => {
                state.mine[job.id] = mine.filter((other) => other.id !== need.id);
                if (!state.mine[job.id].length) delete state.mine[job.id];
                saveState();
              }),
          },
          'Remove',
        );
    const unfinished = card && card[1].raw.length < 3;
    return el(
      'li',
      { className: 'need' },
      el('p', { className: 'name' }, need.quote || need.what),
      isFact
        ? removeButton && el('div', { className: 'do' }, removeButton)
        : card
          ? [
              el(
                'button',
                {
                  className: 'did',
                  onclick: () =>
                    goTo(
                      unfinished
                        ? { p: 'ask', n: need.id, from: thisPage() }
                        : { p: 'card', k: card[0], from: thisPage() },
                    ),
                },
                shorten(card[1].did),
              ),
              el(
                'div',
                { className: 'do' },
                el(
                  'button',
                  {
                    id: 'q-' + need.id,
                    onclick: () => goTo({ p: 'write', r: job.id, n: need.id, from: thisPage() }),
                  },
                  state.drafts[job.id + '|' + need.id]?.v?.[1] ? 'My two versions' : 'Sharpen it',
                ),
                removeButton,
              ),
            ]
          : similar
            ? [
                el('p', { className: 'meta' }, 'Does this one count?'),
                el('p', {}, shorten(similar[1].did)),
                el(
                  'div',
                  { className: 'do' },
                  el(
                    'button',
                    {
                      id: 'q-' + need.id,
                      onclick: () =>
                        updateAndFocus('q-' + need.id, () =>
                          updateCard(similar[0], { needs: [...similar[1].needs, need.id] }),
                        ),
                    },
                    'Yes',
                  ),
                  el(
                    'button',
                    {
                      onclick: () =>
                        updateAndFocus('q-' + need.id, () =>
                          rejectedMatches.add(similar[0] + need.id),
                        ),
                    },
                    'No',
                  ),
                  removeButton,
                ),
              ]
            : [
                state.asks[needKey(need)]?.s === 'none' &&
                  el('p', { className: 'meta' }, 'Not yet'),
                el('div', { className: 'do' }, answer, removeButton),
              ],
    );
  };
  const required = needs.filter((need) => need.must),
    optional = needs.filter((need) => !need.must),
    onlyMentions = !job.needs && job.need?.length > 0,
    isRead = job.needs || onlyMentions,
    pasteField =
      view.paste &&
      textArea('p-' + job.id, 'Paste the ad, or the part that says what they want', 12000);
  const useButton =
    pasteField &&
    enableWhenFilled(
      pasteField,
      el(
        'button',
        {
          id: 'use',
          className: 'main',
          onclick: async () => {
            let found = null;
            const pasted = pasteField.value;
            if (HAS_DATABASE) {
              useButton.disabled = true;
              try {
                const reply = await fetch('/api/read', {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ text: pasted }),
                });
                if (reply.ok) found = await reply.json();
              } catch {}
            }
            if (found?.length) {
              const known = mine.map((need) => need.quote),
                add = found
                  .filter((item) => !known.includes(item.quote))
                  .map((need, index) => ({
                    id: `m-${Date.now()}-${index}`,
                    ...need,
                  }));
              delete typedText['p-' + job.id];
              view = { ...view, paste: 0 };
              return updateAndFocus('paste', () => {
                state.mine[job.id] = [...mine, ...add];
                saveState();
              });
            }
            const lines = pasted
                .split(/\n+/)
                .map((line) => line.replace(/^\s*(?:[-•*·–]|\d+[.)])\s*/, '').trim())
                .filter((line) => line.length >= 3 && line.length <= 300),
              known = mine.map((need) => need.what);
            const add = [...new Set(lines)]
              .filter((line) => !known.includes(line))
              .slice(0, Math.max(0, 20 - mine.length))
              .map((what, index) => ({
                id: `m-${Date.now()}-${index}`,
                what,
                quote: what,
                must: true,
                group: 'other',
              }));
            delete typedText['p-' + job.id];
            view = { ...view, paste: 0 };
            updateAndFocus('paste', () => {
              if (add.length) {
                state.mine[job.id] = [...mine, ...add];
                saveState();
              }
            });
          },
        },
        'Use this',
      ),
    );
  return [
    el('h3', {}, onlyMentions ? 'What the ad asks for or mentions' : 'What the ad asks for'),
    onlyMentions &&
      el(
        'ul',
        {},
        job.need.map((text) => el('li', {}, text)),
      ),
    !isRead && !mine.length && el('p', {}, 'Not read here.'),
    job.needs && !needs.length && !job.licence?.length && el('p', {}, 'The ad does not say.'),
    required.length > 0 && el('ul', { style: 'padding:0;margin-top:8px' }, required.map(needRow)),
    optional.length > 0 && [
      el('h3', {}, 'Nice to have'),
      el('ul', { style: 'padding:0' }, optional.map(needRow)),
    ],
    job.licence?.length > 0 && [
      el('h3', {}, 'Licences and certificates'),
      el(
        'ul',
        {},
        job.licence.map((need) =>
          el('li', {}, need.quote || need.what, !need.must && ' (nice to have)'),
        ),
      ),
    ],
    !job.needs &&
      (pasteField
        ? [pasteField, el('div', { className: 'go' }, useButton)]
        : el(
            'div',
            { className: 'go' },
            !isRead &&
              !mine.length &&
              el(
                'a',
                { className: 'btn', href: job.url, target: '_blank', rel: 'noopener' },
                'Original ad',
              ),
            el(
              'button',
              {
                id: 'paste',
                onclick: () => {
                  view = { ...view, paste: 1 };
                  updateAndFocus('p-' + job.id, () => {});
                },
              },
              'Paste what it asks for',
            ),
          )),
  ];
};
