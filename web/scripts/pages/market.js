const percent = (value) =>
  (value > 0 ? '+' : value < 0 ? '−' : '') + Math.abs(value).toFixed(1) + '%';

const direction = (value) => (value > 0 ? 'up' : value < 0 ? 'down' : '');

const sparkline = (points, change) => {
  const xOf = (index) => 2 + (index * 72) / (points.length - 1),
    yOf = (value) => 32 - (Math.min(115, Math.max(85, value)) - 85),
    box = el('span');
  box.innerHTML = `<svg viewBox="0 0 76 34" class="${direction(change)}" aria-hidden="true"><path d="M2 17h72" stroke="var(--line)" stroke-width="1.5"/><polyline points="${points.map((value, index) => xOf(index).toFixed(1) + ',' + yOf(+value).toFixed(1)).join(' ')}" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
  return box;
};

const industryRow = (industry) =>
  el(
    'li',
    {},
    el(
      'div',
      {},
      el('b', {}, industry.name),
      el('small', {}, industry.jobs.toLocaleString('en-NZ') + ' jobs'),
      industry.note && el('small', {}, industry.note),
    ),
    sparkline(industry.line, industry.y3),
    el(
      'div',
      { className: 'v' },
      el('b', { className: direction(industry.y3) }, percent(industry.y3)),
      el(
        'small',
        {},
        '1 yr ',
        el('span', { className: direction(industry.y1) }, percent(industry.y1)),
      ),
    ),
  );

const MONTHS =
  'January February March April May June July August September October November December'.split(
    ' ',
  );

const marketPage = () => {
  const figures = DATA.market,
    [year, month] = figures.month.split('.');
  return [
    el(
      'article',
      { className: 'panel in' },
      el('h2', {}, 'The districts'),
      el(
        'p',
        { className: 'meta' },
        `Filled jobs by industry, 3-year change. ${MONTHS[month - 1]} ${year} compared with ${MONTHS[month - 1]} ${year - 3}`,
      ),
      el(
        'ul',
        { className: 'mk wide' },
        industryRow({ ...figures.all, name: 'All industries' }),
        figures.rows.map(industryRow),
      ),
      el(
        'p',
        { className: 'meta', style: 'margin-top:14px' },
        'These are filled jobs, not job ads. New numbers come every month. The last three months are provisional. Source: Stats NZ, Employment indicators.' +
          (figures.checked ? ` Checked ${shortDate(figures.checked)}.` : ''),
      ),
    ),
  ];
};
