/* my papers for one job, only in my own copy: what each paragraph has to do, how real people did it, and my own words. Typing is kept here until the folder has it */
const PAPERS = {};

const callApi = async (address, body, method) => {
  const reply = await fetch(
    address,
    body && {
      method: method || 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    },
  );
  if (!reply.ok) throw Object.assign(new Error(), { code: reply.status });
  return reply.json();
};

const papersFor = (job) => {
  if (!HAS_DATABASE) return null;
  if (!(job.id in PAPERS)) {
    PAPERS[job.id] = null;
    callApi('/api/papers?url=' + encodeURIComponent(job.url))
      .then((papers) => {
        PAPERS[job.id] = papers;
        if (papers && view.p === 'chase' && view.r === job.id) updateAndFocus('n', () => {});
      })
      .catch(() => {
        delete PAPERS[job.id];
      });
  }
  return PAPERS[job.id];
};

let savingPart = Promise.resolve();

const draftKey = (folder, name) => 'xindong-paper-' + folder + '|' + name;

const readDraft = (key) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};

const storeDraft = (key, text) => {
  try {
    text === null ? localStorage.removeItem(key) : localStorage.setItem(key, text);
  } catch {}
};

const myText = (papers, part) => readDraft(draftKey(papers.dir, part.id)) ?? part.mine ?? '';

/* a line I kept from someone else and left as it was is still theirs */
const plainWords = (text) =>
  text
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();

const hasBorrowedLine = (papers, part) => {
  const mine = ` ${plainWords(myText(papers, part))} `;
  return part.kept.some((line) => {
    const words = plainWords(line).split(' ');
    for (let start = 0; start + 7 <= words.length; start++)
      if (mine.includes(` ${words.slice(start, start + 7).join(' ')} `)) return true;
    return words.length > 3 && words.length < 7 && mine.includes(` ${words.join(' ')} `);
  });
};

const savePart = (papers, part, text, tell) => {
  const key = draftKey(papers.dir, part.id);
  savingPart = savingPart.then(async () => {
    if (readDraft(key) !== text) return;
    try {
      await callApi('/api/part', { dir: papers.dir, id: part.id, text: text });
      part.mine = text;
      if (readDraft(key) === text) storeDraft(key, null);
      tell('Saved');
    } catch {
      tell('Not saved yet. I keep it here.');
    }
  });
  return savingPart;
};

const pdfButton = (papers, name, id, wait) => {
  const status = el('span', { role: 'status' }),
    button = el(
      'button',
      {
        id,
        onclick: async () => {
          const problem = wait?.();
          if (problem) {
            status.textContent = ' ' + problem;
            return;
          }
          button.disabled = true;
          status.textContent = ' Making it…';
          try {
            await savingPart;
            const made = await callApi('/api/pdf', { dir: papers.dir, name }, 'POST');
            status.replaceChildren(
              ' ',
              externalLink(
                `Open the PDF. ${countOf(made.pages, 'page')}`,
                `/papers/${encodeURIComponent(papers.dir)}/${encodeURIComponent(name.replace(/\.md$/, ''))}.pdf?${Date.now()}`,
              ),
              made.pages > made.limit ? ` It should be ${made.limit}.` : '',
            );
          } catch {
            status.textContent = ' No PDF this time. I try again.';
          }
          button.disabled = false;
        },
      },
      'Make the PDF',
    );
  return [button, status];
};

/* how writers practise: one small drill beside each question and a clock that only counts */
const drillTimer = (drill, onClock) => {
  let end = 0,
    timer;
  const clockFace = el('span', { role: 'timer' }),
    button = el(
      'button',
      {
        onclick: () => {
          clearInterval(timer);
          if (end) {
            end = 0;
            clockFace.textContent = '';
            button.textContent = countOf(drill.min, 'minute');
            onClock(false);
            return;
          }
          instructions.hidden = false;
          onClock(true);
          end = Date.now() + drill.min * 6e4;
          button.textContent = 'Stop';
          const tick = () => {
            const secondsLeft = Math.max(0, Math.ceil((end - Date.now()) / 1000));
            if (!clockFace.isConnected) return clearInterval(timer);
            clockFace.textContent = secondsLeft
              ? `${Math.floor(secondsLeft / 60)}:${String(secondsLeft % 60).padStart(2, '0')}`
              : 'Time';
            if (!secondsLeft) {
              clearInterval(timer);
              end = 0;
              button.textContent = countOf(drill.min, 'minute');
              onClock(false);
            }
          };
          timer = setInterval(tick, 500);
          tick();
        },
      },
      countOf(drill.min, 'minute'),
    );
  const instructions = el(
    'div',
    { hidden: true },
    el('p', {}, drill.do),
    el('p', { className: 'meta' }, externalLink(drill.who, drill.url)),
  );
  return el(
    'div',
    { className: 'drill' },
    instructions,
    el('div', { className: 'do' }, button, clockFace),
  );
};

const letterFile = (papers) => papers.papers.find((file) => file.name.includes('cover-letter'));
