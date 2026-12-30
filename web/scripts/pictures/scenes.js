const SCENES = {
  drone: [
    '#b4cdeb',
    '<path fill="#82b396" d="M96 40C150-20 330-30 390 40c50 60 30 180-60 210-90 26-220 10-256-70-18-46-10-104 22-140z" style="filter:var(--deep)"/><path fill="#f9d978" d="M196 66c40-22 110-14 128 24 18 42-20 84-74 86-50 2-88-24-86-60 2-22 14-40 32-50z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#fff8ea" stroke-width="8" d="M128 58C180 4 300 4 352 60c40 56 10 130-50 150M150 200c-34-30-44-76-22-142"/></g><ellipse fill="#e2585f" cx="252" cy="112" rx="20" ry="20" style="filter:var(--deep)"/>',
  ],
  bird: [
    '#82b396',
    '<path stroke="#fff8ea" stroke-width="1" d="M0 0"/><ellipse fill="#c79a78" cx="144" cy="170" rx="124" ry="104" style="filter:var(--deep)"/><ellipse fill="#c79a78" cx="268" cy="82" rx="46" ry="46" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#fff0bd" stroke-width="9" d="M78 118c-20 30-26 60-20 92M122 96c-24 40-30 80-22 116M168 92c-16 42-18 84-8 120M214 112c-4 32-4 64 4 96"/><path stroke="#ec7d47" stroke-width="13" d="M304 90c26 20 44 48 52 84"/></g><ellipse fill="#4a423e" cx="280" cy="72" rx="7" ry="7" style="filter:var(--deep)"/>',
  ],
  rock: [
    '#d0c3ea',
    '<path fill="#fff8ea" d="M58 220L104 84l92-52 104 26 62 162z" style="filter:var(--deep)"/><path fill="#e5879c" d="M196 32l104 26 62 162h-96z" style="filter:var(--deep)"/><path fill="#f9d978" d="M300 220l44-62 60-12v74z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#ec7d47" stroke-width="9" d="M196 36l24 78-34 60 14 40M112 92l70 26"/></g>',
  ],
  kids: [
    '#f9d978',
    '<path fill="#ec9186" d="M40 178L262 6l52 66L92 244z" style="filter:var(--deep)"/><path fill="#fff8ea" d="M262 6l78-24-26 90z" style="filter:var(--deep)"/><path fill="#7398e4" d="M312-10l28-8-10 32z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#f7cbdb" stroke-width="10" d="M66 196L286 28"/><path stroke="#82b396" stroke-width="11" d="M226 190c26-26 44 20 70-6s44 20 82-12"/></g>',
  ],
  dress: [
    '#f7cbdb',
    '<path fill="#e5879c" d="M150-10h100l-14 62c70 40 110 100 122 170H42C54 152 94 92 164 52z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#f9d978" stroke-width="11" d="M170 60c-28 48-52 98-62 156M200 58c2 54 0 106-4 160M230 60c32 46 54 98 64 156"/><path stroke="#f8c64b" stroke-width="12" d="M158 50c28 10 56 10 84 0"/></g>',
  ],
  museum: [
    '#eda268',
    '<path fill="#fff8ea" d="M84 14l226-10 10 190-228 12z" style="filter:var(--deep)"/><path fill="#b4cdeb" d="M112 40l172-8 8 136-172 8z" style="filter:var(--deep)"/><path fill="#82b396" d="M118 126c40-30 70 8 104-14 26-16 46-14 68-4l2 60-172 8z" style="filter:var(--deep)"/><ellipse fill="#e2585f" cx="232" cy="72" rx="20" ry="20" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#f9d978" stroke-width="8" d="M126 150c36-22 62 6 96-10 24-12 42-10 60-6"/></g>',
  ],
  stage: [
    '#d0c3ea',
    '<ellipse fill="#f9d978" cx="200" cy="190" rx="130" ry="44" style="filter:var(--deep)"/><path fill="#ec9186" d="M-10-10h150c-10 80-50 150-150 180zM410-10H260c10 80 50 150 150 180z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#f7cbdb" stroke-width="8" d="M34-4c0 50-10 90-30 124M82-4c-4 56-24 104-58 146M366-4c0 50 10 90 30 124M318-4c4 56 24 104 58 146"/><path stroke="#4a423e" stroke-width="9" d="M200 184v-80M176 186h48"/></g><ellipse fill="#e2585f" cx="200" cy="94" rx="13" ry="19" style="filter:var(--deep)"/>',
  ],
  plant: [
    '#fff0bd',
    '<path fill="#82b396" d="M196 214C80 210 26 130 40 22c108-4 168 70 156 192z" style="filter:var(--deep)"/><path fill="#a9c98a" d="M204 214c-8-96 50-160 156-150 6 92-52 152-156 150z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#fff8ea" stroke-width="8" d="M64 46c56 40 98 92 126 160M78 100c22-4 36-2 48 6M94 142c22-4 40-2 58 8M108 50c4 14 4 28 0 40"/><path stroke="#82b396" stroke-width="8" d="M336 86c-54 30-96 70-126 124M262 96c6 14 8 28 4 40M338 134c-20-4-38-2-54 6"/></g><circle fill="#e2585f" cx="306" cy="92" r="11" style="filter:var(--deep)"/>',
  ],
  town: [
    '#b4cdeb',
    '<path fill="#fff8ea" d="M34 92h112v130H34z" style="filter:var(--deep)"/><path fill="#ec9186" d="M20 96L88 28l72 68z" style="filter:var(--deep)"/><path fill="#f9d978" d="M160 30h92v190h-92z" style="filter:var(--deep)"/><path fill="#e5879c" d="M270 104h110v118H270z" style="filter:var(--deep)"/><path fill="#82b396" d="M256 108l68-52 72 52z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#eda268" stroke-width="10" d="M184 62h42M184 96h42M184 130h42"/><path stroke="#4a423e" stroke-width="11" d="M326 216v-50"/><path stroke="#7398e4" stroke-width="11" d="M88 216v-54"/></g>',
  ],
  cow: [
    '#b7d59a',
    '<path fill="#fff8ea" d="M-10 74C40 40 190 44 238 70c24 14 22 60 14 150H-10z" style="filter:var(--deep)"/><path fill="#4a423e" d="M30 66c40-16 90-8 86 26-6 34-56 40-84 20-16-14-18-36-2-46zM168 118c30-12 66 4 58 40-8 30-52 30-66 6-10-18-8-38 8-46z" style="filter:var(--deep)"/><path fill="#fff8ea" d="M250 40c34-20 92-14 104 16 12 34-2 96-46 100-46 2-78-84-58-116z" style="filter:var(--deep)"/><path fill="#4a423e" d="M250 44c-30-22-44 0-36 20 14 12 30 6 40-4zM350 48c26-22 44-4 38 14-10 14-26 8-36 0z" style="filter:var(--deep)"/><path fill="#f7cbdb" d="M270 122c20-14 62-14 74 2 8 24-14 40-40 40s-42-20-34-42z" style="filter:var(--deep)"/><ellipse fill="#4a423e" cx="284" cy="84" rx="6" ry="6" style="filter:var(--deep)"/><ellipse fill="#4a423e" cx="328" cy="84" rx="6" ry="6" style="filter:var(--deep)"/><ellipse fill="#e5879c" cx="294" cy="140" rx="5" ry="7" style="filter:var(--deep)"/><ellipse fill="#e5879c" cx="318" cy="140" rx="5" ry="7" style="filter:var(--deep)"/><rect fill="#f8c64b" x="222" y="58" width="20" height="24" rx="5" transform="rotate(12 232 70)" style="filter:var(--deep)"/>',
  ],
  boxes: [
    '#ec9186',
    '<path fill="#c79a78" d="M30 96l128-14 14 140H42z" style="filter:var(--deep)"/><path fill="#f9d978" d="M176 40l146-10 12 192H188z" style="filter:var(--deep)"/><path fill="#fff8ea" d="M66 6l84-6 8 82-86 8z" style="filter:var(--deep)"/><path fill="#eda268" d="M342 128l70-6v100h-62z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#fff8ea" stroke-width="12" d="M94 92l10 124M244 38l12 178"/><path stroke="#e2585f" stroke-width="9" d="M112 6l6 78"/></g>',
  ],
  toys: [
    '#d0c3ea',
    '<ellipse fill="#ec9186" cx="96" cy="92" rx="66" ry="78" style="filter:var(--deep)"/><ellipse fill="#f9d978" cx="214" cy="64" rx="70" ry="80" style="filter:var(--deep)"/><ellipse fill="#7398e4" cx="328" cy="108" rx="62" ry="74" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#f7cbdb" stroke-width="9" d="M58 84c2-26 14-40 34-46"/><path stroke="#eda268" stroke-width="9" d="M170 56c4-28 18-40 40-46"/><path stroke="#fff8ea" stroke-width="9" d="M292 98c4-24 14-34 32-38"/><path stroke="#4a423e" stroke-width="5" d="M100 170c10 20-8 30 2 50M218 146c12 28-10 44 2 76M326 184c-8 12 6 20 0 36"/></g>',
  ],
  rocket: [
    '#8f9fd4',
    '<path fill="#fff8ea" d="M150 176C130 96 200 4 330-14c10 124-60 200-146 214z" style="filter:var(--deep)"/><path fill="#ec9186" d="M146 116l-68 46 76 10zM204 192l-14 66 62-78z" style="filter:var(--deep)"/><ellipse fill="#b4cdeb" cx="254" cy="74" rx="26" ry="26" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#ec7d47" stroke-width="14" d="M140 196c-24 6-40 20-56 40M158 206c-10 8-18 18-24 34M124 184c-26 0-50 10-70 28"/><path stroke="#e5879c" stroke-width="8" d="M296 6c10 10 20 16 30 20"/></g>',
  ],
  ledger: [
    '#f7cbdb',
    '<path fill="#fff8ea" d="M110-10h180l8 188-24-14-20 18-24-16-22 18-24-18-22 16-22-18-34 16z" style="filter:var(--deep)"/><path fill="#f9d978" d="M250 110h170v110H250z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#82b396" stroke-width="9" d="M140 34h92M140 66h118M140 98h60"/><path stroke="#4ba878" stroke-width="14" d="M288 164l28 28 62-62"/></g>',
  ],
  shop: [
    '#82b396',
    '<path fill="#fff8ea" d="M50 80h300v150H50z" style="filter:var(--deep)"/><path fill="#ec9186" d="M40-4h64v88c0 32-64 32-64 0zM168-4h64v88c0 32-64 32-64 0zM296-4h64v88c0 32-64 32-64 0z" style="filter:var(--deep)"/><path fill="#f7cbdb" d="M104-4h64v88c0 32-64 32-64 0zM232-4h64v88c0 32-64 32-64 0z" style="filter:var(--deep)"/><path fill="#f8c64b" d="M226 134h74v96h-74z" style="filter:var(--deep)"/><path fill="#b4cdeb" d="M88 134h106v52H88z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#fff8ea" stroke-width="7" d="M104 172l28-26M136 176l34-30"/></g>',
  ],
  chart: [
    '#b4cdeb',
    '<path fill="#f9d978" d="M42 134l74-4 4 90H46z" style="filter:var(--deep)"/><path fill="#ec9186" d="M146 84l76-4 4 140h-76z" style="filter:var(--deep)"/><path fill="#82b396" d="M254 24l78-4 4 200h-78z" style="filter:var(--deep)"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"><path stroke="#e2585f" stroke-width="10" d="M40 104c50-6 70-20 104-40s70-36 122-60M266 4l-36-4M266 4l-14 32"/></g>',
  ],
};

const scenePicture = (name, ...extras) => {
  const art = el('div', { className: 'art' });
  art.innerHTML = `<svg viewBox="0 0 400 210" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path fill="${SCENES[name][0]}" d="M0 0h400v210H0z"/>${SCENES[name][1]}</svg>`;
  art.append(...extras.filter(Boolean));
  return art;
};
