const TODAY = new Date().toLocaleDateString('en-CA', { timeZone: 'Pacific/Auckland' });

const daysSince = (date) => Math.round((Date.parse(TODAY) - Date.parse(date)) / 864e5);

const shortDate = (date) =>
  new Date(date + 'T12:00Z').toLocaleDateString('en-NZ', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  });

const countOf = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;

const howLongAgo = (date) => {
  const days = daysSince(date);
  return days <= 0 ? 'today' : days === 1 ? 'yesterday' : days + ' days ago';
};
