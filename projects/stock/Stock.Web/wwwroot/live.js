// Keeps the counts on an open product page current while the online shop is selling.
const total = document.getElementById('total');
setInterval(async () => {
  const response = await fetch('/api/stock/' + encodeURIComponent(total.dataset.sku));
  if (!response.ok) return;
  const stock = await response.json();
  total.textContent = stock.total;
  for (const level of stock.levels) document.querySelector(`[data-location="${level.locationId}"]`).textContent = level.onHand;
}, 5000);
