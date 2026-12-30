const coin = (x, y, scale = 1) =>
  `<g transform="translate(${x} ${y}) scale(${scale})"><circle r="13" fill="#f8c64b" style="filter:var(--deep)"/><path d="M0-6V6" stroke="#b9801f" stroke-width="3.5" stroke-linecap="round"/></g>`;

const MONSTER_BODIES = [
  'M88 232C66 128 108 62 200 60s138 70 112 172z',
  'M118 232V112q0-50 48-50h68q48 0 48 50v120z',
  'M70 232c-10-70 26-98 66-102 8-44 28-68 64-68s56 24 64 68c40 4 76 32 66 102z',
  'M84 232l14-40-20-22 26-16-8-32 32-2 6-32 30 12 22-38 24 36 32-14 4 34 32 4-10 32 26 16-20 22 16 40z',
  'M170 82q30-42 60 0l92 150H78z',
  'M82 232C58 172 86 138 108 134 100 84 142 60 172 78c12-24 52-24 62 2 38-14 66 20 54 58 30 10 46 50 30 94z',
];

const MONSTER_HATS = {
  drone:
    '<path d="M200 66V42" stroke="#4a423e" stroke-width="7"/><ellipse cx="168" cy="40" rx="32" ry="9" fill="A" style="D"/><ellipse cx="232" cy="40" rx="32" ry="9" fill="A" style="D"/>',
  bird: '<g fill="none" stroke="A" stroke-width="13" stroke-linecap="round"><path d="M200 66V26M190 66q-8-20-24-28M210 66q8-20 24-28"/></g>',
  rock: '<path d="M168 70l6-34 18-14 14 48zM200 70l12-54 22 18 2 36z" fill="A" style="D"/>',
  kids: '<path d="M186 68V36l14-24 14 24v32z" fill="A" style="D"/><path d="M194 22l6-10 6 10z" fill="#4a423e"/>',
  dress:
    '<path d="M200 48l-42-22v44zM200 48l42-22v44z" fill="A" style="D"/><circle cx="200" cy="48" r="11" fill="#fff8ea" style="D"/>',
  museum:
    '<path d="M140 62c-4-34 44-40 74-34 34 6 52 24 44 38-30 8-88 8-118-4z" fill="A" style="D"/><path d="M200 28l4-14" stroke="#4a423e" stroke-width="6" stroke-linecap="round"/>',
  stage:
    '<path d="M172 70l28-56 28 56z" fill="A" style="D"/><circle cx="200" cy="14" r="9" fill="#fff8ea" style="D"/>',
  plant:
    '<path d="M200 68C156 66 146 36 148 20c32 0 52 18 52 48zM200 68c0-28 16-44 46-46 2 22-10 44-46 46z" fill="A" style="D"/>',
  town: '<path d="M156 70V46l44-32 44 32v24z" fill="A" style="D"/><path d="M190 70V50h20v20z" fill="#fff8ea"/>',
  cow: '<path d="M160 72c-28-6-34-28-26-48 8 16 22 22 40 26zM240 72c28-6 34-28 26-48-8 16-22 22-40 26z" fill="#fff8ea" style="D"/>',
  boxes:
    '<path d="M168 70V24h64v46z" fill="A" style="D"/><path d="M200 24v46" stroke="#fff8ea" stroke-width="9"/>',
  toys: '<path d="M200 68q-8-12 4-24" stroke="#4a423e" stroke-width="4" fill="none"/><ellipse cx="204" cy="24" rx="21" ry="23" fill="A" style="D"/>',
  rocket:
    '<path d="M182 70c-8-28 2-48 18-62 16 14 26 34 18 62z" fill="#fff8ea" style="D"/><circle cx="200" cy="40" r="8" fill="A"/>',
  ledger:
    '<path d="M174 70V18l9 8 9-8 9 8 9-8 9 8 9-8v52z" fill="#fff8ea" style="D"/><path d="M185 40h30M185 53h20" stroke="A" stroke-width="5" stroke-linecap="round"/>',
  shop: '<path d="M148 34h104l8 34H140z" fill="A" style="D"/><path d="M174 34h26v34h-28zM226 34h26l8 34h-30z" fill="#fff8ea"/>',
  chart: '<path d="M162 70V48h20v22zM190 70V32h20v38zM218 70V14h20v56z" fill="A" style="D"/>',
};

/* one company, one monster: shape, colour and eyes come from its id, the hat from its line of work */
const drawMonster = (company, { lv: level = 1, st: stage = 0, gold = 0 } = {}) => {
  const hash = hashOf(company.id),
    background = SCENES[company.scene][0],
    colours = [
      '#82b396',
      '#e5879c',
      '#f9d978',
      '#b4cdeb',
      '#eda268',
      '#d0c3ea',
      '#ec9186',
      '#c3d9a8',
      '#c99b78',
    ].filter(
      (colour) =>
        colour !== background &&
        !(background === '#d0c3ea' && colour === '#b4cdeb') &&
        !(background === '#b4cdeb' && colour === '#d0c3ea'),
    ),
    colour = colours[hash % colours.length],
    accents = ['#e2585f', '#f8c64b', '#ec7d47', '#5f8be8', '#4ba878'],
    accent = accents[(hash >>> 5) % accents.length],
    ink = '#3a3330',
    depth = 'style="filter:var(--deep)"',
    won = stage === 5,
    lost = stage === 6;
  const eyes = [
      [[200, 112, 27]],
      [
        [172, 114, 20],
        [228, 114, 20],
      ],
      [
        [158, 122, 15],
        [200, 104, 19],
        [242, 122, 15],
      ],
    ][(hash >>> 9) % 3],
    size = level || 2,
    scale = 0.72 + 0.085 * size;
  const eye = ([colour, y, radius], index) =>
    won
      ? `<path d="M${colour - radius * 0.6} ${y - radius * 0.6}l${radius * 1.2} ${radius * 1.2}M${colour + radius * 0.6} ${y - radius * 0.6}l${-radius * 1.2} ${radius * 1.2}" stroke="${ink}" stroke-width="7" stroke-linecap="round"/>`
      : lost || (stage >= 3 && index === 0)
        ? `<path d="M${colour - radius * 0.8} ${y + (lost ? 5 : 0)}q${radius * 0.8} ${lost ? -radius * 1.1 : radius * 0.8} ${radius * 1.6} 0" fill="none" stroke="${ink}" stroke-width="7" stroke-linecap="round"/>`
        : `<circle cx="${colour}" cy="${y}" r="${radius}" fill="#fff8ea" ${depth}/><circle class="pupil" cx="${colour + (stage >= 4 ? radius * 0.3 : 0)}" cy="${y + (stage >= 4 ? -radius * 0.45 : radius * 0.12)}" r="${radius * 0.44}" fill="${ink}"/>` +
          (size >= 3
            ? `<path d="M${colour - radius} ${y - radius * (colour > 200 ? 0.75 : colour < 200 ? 1.35 : 1.1)}L${colour + radius} ${y - radius * (colour > 200 ? 1.35 : colour < 200 ? 0.75 : 1.1)}" stroke="${ink}" stroke-width="7" stroke-linecap="round"/>`
            : '');
  const toothCount = size + 1,
    mouthWidth = 34 + size * 6,
    mouthY = 158,
    teeth = Array.from({ length: toothCount }, (_, index) => {
      const left = 200 - mouthWidth + (index * 2 * mouthWidth) / toothCount,
        width = (2 * mouthWidth) / toothCount;
      return `M${left + 2} ${mouthY}h${width - 4}l${-width / 2 + 2} 13z`;
    }).join('');
  const mouth = won
    ? `<path d="M176 ${mouthY + 8}q24-16 48 0" fill="none" stroke="${ink}" stroke-width="7" stroke-linecap="round"/><path d="M200 ${mouthY + 1}h20v14q-10 12-20 0z" fill="#e5879c"/>`
    : gold || lost
      ? `<path d="M${200 - mouthWidth} ${mouthY}h${2 * mouthWidth}q-4 ${lost ? 46 : 36}-${mouthWidth} ${lost ? 46 : 36}t-${mouthWidth}-${lost ? 46 : 36}z" fill="${ink}"/><path d="${teeth}" fill="#fff8ea"/>${gold ? coin(200, mouthY + 19, 1.05) : ''}`
      : `<path d="M${200 - mouthWidth * 0.8} ${mouthY + 8}h${mouthWidth * 1.6}" stroke="${ink}" stroke-width="7" stroke-linecap="round"/><path d="M${200 - mouthWidth * 0.45} ${mouthY}v16M200 ${mouthY}v16M${200 + mouthWidth * 0.45} ${mouthY}v16" stroke="${ink}" stroke-width="5" stroke-linecap="round"/>`;
  const horns =
      size >= 3
        ? `<path d="M136 96C104 88 96 58 106 36c10 22 26 28 50 32zM264 96c32-8 40-38 30-60-10 22-26 28-50 32z" fill="#fff8ea" ${depth}/>`
        : '',
    spikes =
      size >= 4
        ? `<path d="M200 100L62 116l138 46zM200 150L50 182l150 38zM200 100l138 16-138 46zM200 150l150 32-150 38z" fill="${accent}" ${depth}/>`
        : '',
    top =
      size >= 5
        ? `<path d="M160 72l-8-46 26 18 22-32 22 32 26-18-8 46z" fill="#f8c64b" ${depth}/><circle cx="200" cy="54" r="7" fill="#e2585f"/>`
        : (MONSTER_HATS[company.scene] || '')
            .replaceAll('"D"', '"filter:var(--deep)"')
            .replaceAll('"A"', `"${accent === colour ? '#fff8ea' : accent}"`);
  const hurt =
    (stage >= 1 && !lost
      ? `<g filter="url(#rough)"><path d="M250 172l20-16M256 184l22-18M264 195l18-15" stroke="#e2585f" stroke-width="5" stroke-linecap="round"/></g>`
      : '') +
    (stage >= 2 && !lost
      ? `<g transform="rotate(-24 142 158)"><rect x="118" y="149" width="48" height="19" rx="9" fill="#fff0bd" ${depth}/><path d="M136 154v9M142 154v9M148 154v9" stroke="#d9a878" stroke-width="3"/></g>`
      : '');
  return (
    `<g class="beast" style="--k:${scale};--t:${won ? '14deg' : '0deg'};--y:${won ? 26 : 0}px">${spikes}${horns}<g>${top}</g><path d="${MONSTER_BODIES[(hash >>> 13) % MONSTER_BODIES.length]}" fill="${colour}" ${depth}/>${eyes.map(eye).join('')}${mouth}${hurt}</g>` +
    (won
      ? Array.from({ length: gold || 0 }, (_, index) =>
          coin(58 + (index % 4) * 26 + (index > 3 ? 13 : 0), index > 3 ? 172 : 194, 1.1),
        ).join('')
      : '')
  );
};
