/* a hole in my sentence: I go out, hear the word in real mouths, try it on, and take one home. Never while the clock runs: first I write, then I forage */
const WORD_SOURCES = {
  stories: 'In stories',
  science: 'In science',
  aotearoa: 'In New Zealand',
  talk: 'In talk',
};

const wordForager = (papers, part, field) => {
  const box = el('div', { className: 'forage' }),
    holeButtons = el('div', { className: 'do' }),
    results = el('div');
  box.append(holeButtons, results);
  let selected = '',
    busy = false,
    request = 0,
    selectedAt = -1;
  const isShort = (word) =>
    word &&
    word.length <= 40 &&
    word.split(/\s+/).length <= 4 &&
    /^[\p{L}\s'’-]+$/u.test(word) &&
    (!/\p{Script=Han}/u.test(word) || /^\p{Script=Han}{1,6}$/u.test(word));
  const showHoles = () => {
    const foreign = [...new Set(field.value.match(/\p{Script=Han}+/gu) || [])]
        .filter(isShort)
        .slice(0, 8),
      targets = isShort(selected) && !foreign.includes(selected) ? [selected, ...foreign] : foreign;
    holeButtons.hidden = busy;
    results.hidden = busy;
    holeButtons.replaceChildren(
      ...(targets.length
        ? [
            el('span', { className: 'meta' }, 'I forage for'),
            ...targets.map((word) =>
              el('button', { className: 'fact', onclick: () => hunt(word) }, word),
            ),
          ]
        : []),
    );
  };
  field.addEventListener('select', () => {
    selected = field.value.slice(field.selectionStart, field.selectionEnd).trim();
    selectedAt = field.selectionStart;
    showHoles();
  });
  field.addEventListener('input', () => {
    selected = '';
    showHoles();
  });
  const hunt = async (word) => {
    const thisRequest = ++request,
      chips = el('div', { className: 'true' }),
      pairs = el('div'),
      tasting = el('div'),
      ownWord = el('input', {
        className: 'field',
        maxLength: 40,
        lang: 'en',
        placeholder: 'Another word',
        'aria-label': 'Another word',
        onkeydown: (event) => {
          if (
            event.key === 'Enter' &&
            !event.isComposing &&
            isShort(ownWord.value.trim()) &&
            !/\p{Script=Han}/u.test(ownWord.value)
          ) {
            event.preventDefault();
            tasteWord(ownWord.value.trim());
          }
        },
      });
    const chip = (candidate) =>
      el(
        'button',
        {
          className: 'fact',
          'aria-pressed': false,
          onclick: (event) => {
            for (const button of chips.children)
              button.setAttribute('aria-pressed', button === event.currentTarget);
            tasteWord(candidate);
          },
        },
        candidate,
      );
    const tasteWord = (candidate) => {
      const thisTaste = ++request;
      let heardLine = null;
      const start =
          field.value.startsWith(word, selectedAt) && word === selectedWord
            ? selectedAt
            : field.value.indexOf(word),
        sentenceStart =
          Math.max(
            ...['.', '!', '?', '\u3002', '\uff01', '\uff1f', '\n'].map((mark) =>
              field.value.lastIndexOf(mark, start - 1),
            ),
          ) + 1,
        after = field.value.slice(start + word.length),
        sentenceEnd = after.search(/[.!?\u3002\uff01\uff1f\n]/),
        tryField = el('input', {
          className: 'try',
          value: candidate,
          size: Math.max(3, candidate.length),
          maxLength: 40,
          lang: 'en-NZ',
          'aria-label': 'The word in my sentence',
          oninput: () => (tryField.size = Math.max(3, tryField.value.length)),
        }),
        reason = el('input', {
          className: 'field',
          maxLength: 300,
          placeholder: 'Why this one? Any language.',
          'aria-label': 'Why this one?',
        }),
        origin = el('p', { className: 'meta' }),
        mouths = el('div', { className: 'mouths' }),
        status = el('span', { role: 'status' });
      const takeButton = el(
        'button',
        {
          className: 'main',
          onclick: async () => {
            const chosen = tryField.value.trim();
            if (!chosen) return;
            const holeAt = field.value.startsWith(word, start) ? start : field.value.indexOf(word);
            if (holeAt < 0) {
              status.textContent = 'That hole is gone from my text.';
              return;
            }
            takeButton.disabled = true;
            try {
              papers.pantry = await callApi('/api/pantry', {
                word: candidate,
                hole: word,
                why: reason.value,
                met: heardLine,
              });
            } catch {
              takeButton.disabled = false;
              status.textContent = 'It did not go in. I try again.';
              return;
            }
            field.value =
              field.value.slice(0, holeAt) + chosen + field.value.slice(holeAt + word.length);
            field.dispatchEvent(new Event('input'));
            results.replaceChildren(el('p', { role: 'status' }, `“${candidate}” is in my pantry.`));
            field.focus();
          },
        },
        'I take it',
      );
      tasting.replaceChildren(
        el(
          'p',
          { className: 'mine' },
          start >= 0
            ? [
                field.value.slice(sentenceStart, start).trimStart(),
                tryField,
                after.slice(0, sentenceEnd < 0 ? undefined : sentenceEnd + 1),
              ]
            : tryField,
        ),
        origin,
        mouths,
        reason,
        el('div', { className: 'do' }, takeButton, status),
      );
      callApi('/api/taste?part=origin&w=' + encodeURIComponent(candidate))
        .then((found) => {
          if (thisTaste === request && !found.quiet)
            origin.replaceChildren(
              ...[found.means?.[0], found.come].filter(Boolean).flatMap((on) => [on, el('br')]),
              externalLink('Wiktionary', found.url),
            );
        })
        .catch(() => {});
      for (const [source, name] of Object.entries(WORD_SOURCES)) {
        const box = el(
          'div',
          { className: 'voice' },
          el('p', { className: 'name' }, name),
          el('p', { className: 'meta' }, '…'),
        );
        mouths.append(box);
        callApi(`/api/taste?part=${source}&w=${encodeURIComponent(candidate)}`)
          .catch(() => ({ quiet: true }))
          .then((found) => {
            if (found.quiet || !found.lines.length)
              return box.replaceChildren(
                el('p', { className: 'name' }, name),
                el(
                  'p',
                  { className: 'meta' },
                  found.quiet ? 'No answer right now.' : 'Nobody says it here.',
                ),
              );
            box.replaceChildren(
              el('p', { className: 'name' }, name),
              ...found.lines.map((line) =>
                el(
                  'div',
                  { className: 'heard' },
                  el(
                    'button',
                    {
                      'aria-pressed': false,
                      onclick: (event) => {
                        const isOn = event.currentTarget.getAttribute('aria-pressed') !== 'true';
                        for (const button of mouths.querySelectorAll('.heard button'))
                          button.setAttribute('aria-pressed', false);
                        event.currentTarget.setAttribute('aria-pressed', isOn);
                        heardLine = isOn ? line : null;
                      },
                    },
                    line.text,
                  ),
                  el('p', { className: 'meta' }, externalLink(line.who, line.url)),
                ),
              ),
            );
          });
      }
    };
    const selectedWord = selected;
    results.replaceChildren(
      el(
        'div',
        { className: 'hunt' },
        el(
          'div',
          { className: 'do' },
          el('h4', {}, word),
          el(
            'button',
            {
              'aria-label': 'I stop looking',
              onclick: () => {
                request++;
                results.replaceChildren();
              },
            },
            icon('cross'),
          ),
        ),
        chips,
        pairs,
        ownWord,
        tasting,
      ),
    );
    chips.append(el('span', { className: 'meta' }, '…'));
    try {
      const found = await callApi('/api/find?w=' + encodeURIComponent(word));
      if (thisRequest !== request && !tasting.childNodes.length) return;
      chips.replaceChildren(
        ...(found.words.length
          ? found.words.map(chip)
          : [el('span', { className: 'meta' }, 'No single word came back.')]),
      );
      pairs.replaceChildren(
        ...found.pairs.map((pair) =>
          el(
            'p',
            { className: 'pair' },
            el('span', { lang: 'zh' }, pair.zh),
            ' ',
            externalLink(pair.en, pair.url),
          ),
        ),
      );
      if (!/\p{Script=Han}/u.test(word)) chips.append(chip(word));
    } catch {
      chips.replaceChildren(el('span', { className: 'meta' }, 'No answer right now.'));
    }
  };
  showHoles();
  return {
    box,
    clock: (on) => {
      busy = on;
      showHoles();
    },
  };
};
