/* the letter is a land: one place for each question, in any order. A place has colour once my words are in it */
const PLACES = [
  [
    '#f7cbdb',
    '<path fill="#82b396" d="M4 98C24 40 52 22 70 24c22 2 38 40 48 74z" style="filter:var(--deep)"/><path d="M71 28V4" stroke="#3a3330" stroke-width="4" stroke-linecap="round"/><path fill="#e2585f" d="M73 4l26 8-26 9z"/><path fill="none" stroke="#fff8ea" stroke-width="4" stroke-linecap="round" filter="url(#rough)" d="M34 92c22-10 6-24 26-32 10-4 4-14 10-22"/>',
  ],
  [
    '#c3d9a8',
    '<path fill="#c99b78" d="M48 98c6-20 4-34 0-46h24c-4 14-4 28 4 46z" style="filter:var(--deep)"/><path fill="#4ba878" d="M12 44C8 18 34 2 58 6c28-6 52 12 50 36-2 22-30 24-48 20-22 6-46 2-48-18z" style="filter:var(--deep)"/><ellipse cx="60" cy="74" rx="6" ry="9" fill="#3a3330"/><path fill="none" stroke="#fff8ea" stroke-width="4" stroke-linecap="round" filter="url(#rough)" d="M30 40c4-14 16-20 28-20M78 24c10 2 16 8 18 16"/>',
  ],
  [
    '#f9d978',
    '<path fill="#5f8be8" d="M6 74c2-20 30-26 56-24 30 0 54 8 52 26-2 16-30 22-56 20-28 0-54-6-52-22z" style="filter:var(--deep)"/><path fill="none" stroke="#fff8ea" stroke-width="4" stroke-linecap="round" filter="url(#rough)" d="M30 72c10-5 18-5 26 0M62 84c10-5 18-5 26 0"/><path d="M92 58V14M104 62V26" stroke="#3a3330" stroke-width="4" stroke-linecap="round"/><path d="M92 30V14M104 40V26" stroke="#c99b78" stroke-width="10" stroke-linecap="round"/>',
  ],
  [
    '#d0c3ea',
    '<path fill="#fff8ea" d="M24 50h72v48H24z" style="filter:var(--deep)"/><path fill="#ec7d47" d="M10 54L58 12l52 42z" style="filter:var(--deep)"/><path fill="#f8c64b" d="M36 62h18v16H36z"/><path fill="#3a3330" d="M68 98V68q9-10 18 0v30z"/><path fill="none" stroke="#fff8ea" stroke-width="4" stroke-linecap="round" filter="url(#rough)" d="M38 42l20-17 22 17"/>',
  ],
];

const placePicture = (index) => {
  const box = el('span', { className: 'spot', 'aria-hidden': 'true' });
  box.innerHTML = `<svg viewBox="0 0 120 104">${PLACES[index % 4][1]}</svg>`;
  return box;
};

/* what lies around: words from their ad, pieces of my own life, people who stood here before me, words from my pantry. Every one is real, and I only see it when I pick it up */
const THINGS = {
  leaf: [
    'A leaf',
    'They wrote',
    '<path fill="#2f8a63" d="M24 44C4 34 6 12 26 4c18 10 18 30-2 40z" style="filter:var(--deep)"/><path d="M25 12v32M25 26l8-6M25 32l-8-6" fill="none" stroke="#fff8ea" stroke-width="2.500" stroke-linecap="round"/>',
  ],
  nut: [
    'An acorn',
    'Mine',
    '<path fill="#d98a4e" d="M10 20h28c2 14-8 22-14 26-6-4-16-12-14-26z" style="filter:var(--deep)"/><path fill="#7a4f35" d="M7 21C6 8 16 6 24 6s18 2 17 15q-17 5-34 0z"/><path d="M24 7V2" stroke="#7a4f35" stroke-width="4" stroke-linecap="round"/>',
  ],
  feather: [
    'A feather',
    '',
    '<path fill="#fff8ea" d="M10 40C6 20 20 4 42 4c2 20-10 36-32 36z" style="filter:var(--deep)"/><path d="M5 46C14 32 22 22 34 12M18 28l-3-9M24 32l10-1" fill="none" stroke="#5f8be8" stroke-width="3" stroke-linecap="round"/>',
  ],
  berry: [
    'A berry',
    'From my pantry',
    '<path d="M16 28C18 14 26 8 34 5M33 32C34 18 32 10 34 5" fill="none" stroke="#2f8a63" stroke-width="3" stroke-linecap="round"/><circle cx="15" cy="34" r="10" fill="#e2585f"/><circle cx="34" cy="37" r="9" fill="#c93f56"/>',
  ],
};

const thingPicture = (kind) => {
  const box = el('span', { 'aria-hidden': 'true' });
  box.innerHTML = `<svg viewBox="0 0 48 48">${THINGS[kind][2]}</svg>`;
  return box;
};
