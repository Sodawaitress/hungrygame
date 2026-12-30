const foodPicture = (
  name,
  box = '0 0 200 200',
  body = `<use href="#f-${name}" width="200" height="200"/>`,
) => {
  const holder = el('div');
  holder.innerHTML = `<svg viewBox="${box}" aria-hidden="true">${body}</svg>`;
  return holder.firstChild;
};

const plateIcon = (plate) =>
  el('span', { className: `bit ${plate}-c`, title: PLATES[plate] }, foodPicture(plate));

const plateIcons = (job) =>
  Object.keys(PLATES)
    .filter((plate) => platesOf(job).includes(plate))
    .map(plateIcon);

const ICONS = {
  star: '<path d="M12 2.500l2.900 6.200 6.800.8-5 4.600 1.300 6.700-6-3.400-6 3.400 1.300-6.700-5-4.600 6.800-.8z" fill="currentColor"/>',
  heart:
    '<path d="M12 20.5C5 15.5 2.5 12 2.5 8.500a4.800 4.800 0 019.500-1.500 4.800 4.800 0 019.500 1.500c0 3.500-2.500 7-9.500 12z" fill="currentColor"/>',
  cross:
    '<path d="M5.500 5.500l13 13M18.500 5.500l-13 13" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>',
};

const icon = (name) => {
  const box = el('div');
  box.innerHTML = `<svg viewBox="0 0 24 24" fill="none" aria-hidden="true">${ICONS[name]}</svg>`;
  return box.firstChild;
};

const EMPTY_PLATE =
  '<circle cx="150" cy="150" r="134" fill="var(--well)"/><circle cx="150" cy="150" r="88" fill="var(--card)"/><g fill="none" stroke="#eda268" stroke-width="8" stroke-linecap="round" filter="url(#rough)"><path d="M112 176l24-10M170 122l18 4M150 190l6 2"/></g>';
