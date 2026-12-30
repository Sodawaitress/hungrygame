/* a hole in my sentence: I go out, hear the word in real mouths, try it on, and take one home. Never while the clock runs: first I write, then I forage */
const WORD_SOURCES = {
  stories: 'In stories',
  science: 'In science',
  aotearoa: 'In New Zealand',
  talk: 'In talk',
};

const hasChinese = (text) => /\p{Script=Han}/u.test(text);

/* a word or a short phrase, something a dictionary can answer */
const isShortPhrase = (word) =>
  word &&
  word.length <= 40 &&
  word.split(/\s+/).length <= 4 &&
  /^[\p{L}\s'’-]+$/u.test(word) &&
  (!hasChinese(word) || /^\p{Script=Han}{1,6}$/u.test(word));

/* the sentence around a hole -> what stands before it and what stands after */
const sentenceAround = (text, start, word) => {
  const marks = ['.', '!', '?', '\u3002', '\uff01', '\uff1f', '\n'],
    sentenceStart = Math.max(...marks.map((mark) => text.lastIndexOf(mark, start - 1))) + 1,
    after = text.slice(start + word.length),
    end = after.search(/[.!?\u3002\uff01\uff1f\n]/);
  return [
    text.slice(sentenceStart, start).trimStart(),
    after.slice(0, end < 0 ? undefined : end + 1),
  ];
};

/* how real people use the word, one box for each source; I can tap the line that made me choose it */
const mouthsSaying = (candidate, whenHeard) => {
  const mouths = el('div', { className: 'mouths' });
  const lineButton = (line) => {
    const button = el(
      'button',
      {
        'aria-pressed': false,
        onclick: () => {
          const isOn = button.getAttribute('aria-pressed') !== 'true';
          for (const other of mouths.querySelectorAll('.heard button'))
            other.setAttribute('aria-pressed', false);
          button.setAttribute('aria-pressed', isOn);
          whenHeard(isOn ? line : null);
        },
      },
      line.text,
    );
    return button;
  };
  for (const [source, name] of Object.entries(WORD_SOURCES)) {
    const title = el('p', { className: 'name' }, name),
      say = (text) => el('p', { className: 'meta' }, text),
      box = el('div', { className: 'voice' }, title, say('…'));
    mouths.append(box);
    callApi(`/api/taste?part=${source}&w=${encodeURIComponent(candidate)}`)
      .catch(() => ({ quiet: true }))
      .then((found) => {
        if (found.quiet) return box.replaceChildren(title, say('No answer right now.'));
        if (!found.lines.length) return box.replaceChildren(title, say('Nobody says it here.'));
        box.replaceChildren(
          title,
          ...found.lines.map((line) =>
            el(
              'div',
              { className: 'heard' },
              lineButton(line),
              el('p', { className: 'meta' }, externalLink(line.who, line.url)),
            ),
          ),
        );
      });
  }
  return mouths;
};

/* what the word means and where it comes from */
const originOf = (search, candidate) => {
  const origin = el('p', { className: 'meta' }),
    myNumber = ++search.number;
  callApi('/api/taste?part=origin&w=' + encodeURIComponent(candidate))
    .then((found) => {
      if (myNumber === search.number && !found.quiet)
        origin.replaceChildren(
          ...[found.means?.[0], found.come].filter(Boolean).flatMap((text) => [text, el('br')]),
          externalLink('Wiktionary', found.url),
        );
    })
    .catch(() => {});
  return origin;
};

/* one word tried on in my own sentence, before I take it */
const tasteWord = (search, word, wasSelected, candidate) => {
  const { field } = search;
  let heardLine = null;
  const text = field.value,
    start =
      wasSelected && text.startsWith(word, search.selectedAt)
        ? search.selectedAt
        : text.indexOf(word),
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
    status = el('span', { role: 'status' });
  const take = async () => {
    const chosen = tryField.value.trim();
    if (!chosen) return;
    const holeAt = field.value.startsWith(word, start) ? start : field.value.indexOf(word);
    if (holeAt < 0) {
      status.textContent = 'That hole is gone from my text.';
      return;
    }
    takeButton.disabled = true;
    try {
      search.papers.pantry = await callApi('/api/pantry', {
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
    field.value = field.value.slice(0, holeAt) + chosen + field.value.slice(holeAt + word.length);
    field.dispatchEvent(new Event('input'));
    search.results.replaceChildren(el('p', { role: 'status' }, `“${candidate}” is in my pantry.`));
    field.focus();
  };
  const takeButton = el('button', { className: 'main', onclick: take }, 'I take it'),
    [before, after] = sentenceAround(text, start, word);
  return [
    el('p', { className: 'mine' }, start >= 0 ? [before, tryField, after] : tryField),
    originOf(search, candidate),
    mouthsSaying(candidate, (line) => (heardLine = line)),
    reason,
    el('div', { className: 'do' }, takeButton, status),
  ];
};

/* everything the word could be in English; I tap one to try it on */
const hunt = async (search, word) => {
  const myNumber = ++search.number,
    wasSelected = word === search.selected,
    note = (text) => el('span', { className: 'meta' }, text),
    chips = el('div', { className: 'true' }, note('…')),
    pairs = el('div'),
    tasting = el('div'),
    taste = (candidate) =>
      tasting.replaceChildren(...tasteWord(search, word, wasSelected, candidate)),
    stop = () => {
      search.number++;
      search.results.replaceChildren();
    },
    ownWord = el('input', {
      className: 'field',
      maxLength: 40,
      lang: 'en',
      placeholder: 'Another word',
      'aria-label': 'Another word',
      onkeydown: (event) => {
        const typed = ownWord.value.trim();
        if (event.key !== 'Enter' || event.isComposing) return;
        if (!isShortPhrase(typed) || hasChinese(typed)) return;
        event.preventDefault();
        taste(typed);
      },
    });
  const chip = (candidate) => {
    const button = el(
      'button',
      {
        className: 'fact',
        'aria-pressed': false,
        onclick: () => {
          for (const other of chips.children) other.setAttribute('aria-pressed', other === button);
          taste(candidate);
        },
      },
      candidate,
    );
    return button;
  };
  search.results.replaceChildren(
    el(
      'div',
      { className: 'hunt' },
      el(
        'div',
        { className: 'do' },
        el('h4', {}, word),
        el('button', { 'aria-label': 'I stop looking', onclick: stop }, icon('cross')),
      ),
      chips,
      pairs,
      ownWord,
      tasting,
    ),
  );
  try {
    const found = await callApi('/api/find?w=' + encodeURIComponent(word));
    if (myNumber !== search.number && !tasting.childNodes.length) return;
    chips.replaceChildren(
      ...(found.words.length ? found.words.map(chip) : [note('No single word came back.')]),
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
    if (!hasChinese(word)) chips.append(chip(word));
  } catch {
    chips.replaceChildren(note('No answer right now.'));
  }
};

const wordForager = (papers, part, field) => {
  const holeButtons = el('div', { className: 'do' }),
    results = el('div'),
    box = el('div', { className: 'forage' }, holeButtons, results),
    /* `number` goes up with every question, so a late answer to an old one is ignored */
    search = { papers, field, results, selected: '', selectedAt: -1, number: 0 };
  let busy = false;
  const showHoles = () => {
    const { selected } = search,
      holes = [...new Set(field.value.match(/\p{Script=Han}+/gu) || [])]
        .filter(isShortPhrase)
        .slice(0, 8),
      targets = isShortPhrase(selected) && !holes.includes(selected) ? [selected, ...holes] : holes;
    holeButtons.hidden = busy;
    results.hidden = busy;
    holeButtons.replaceChildren();
    if (targets.length)
      holeButtons.append(
        el('span', { className: 'meta' }, 'I forage for'),
        ...targets.map((word) =>
          el('button', { className: 'fact', onclick: () => hunt(search, word) }, word),
        ),
      );
  };
  field.addEventListener('select', () => {
    search.selected = field.value.slice(field.selectionStart, field.selectionEnd).trim();
    search.selectedAt = field.selectionStart;
    showHoles();
  });
  field.addEventListener('input', () => {
    search.selected = '';
    showHoles();
  });
  showHoles();
  return {
    box,
    clock: (running) => {
      busy = running;
      showHoles();
    },
  };
};
