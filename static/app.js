'use strict';
const search = document.querySelector('#student-search');
if (search) search.addEventListener('input', () => {
  const q = search.value.trim().toLowerCase();
  document.querySelectorAll('#students-table tbody tr').forEach(tr => { tr.hidden = !tr.textContent.toLowerCase().includes(q); });
});
document.querySelectorAll('form[data-confirm]').forEach(form => form.addEventListener('submit', event => {
  if (!window.confirm(form.dataset.confirm)) event.preventDefault();
}));
function draw(canvas) {
  let entries = Object.entries(JSON.parse(canvas.dataset.chart));
  if (canvas.id === 'marks-chart') entries = Array.from(document.querySelectorAll('#marks-table tr[data-score]')).slice(-8).map(tr => [tr.dataset.label, Number(tr.dataset.score)]);
  if (!entries.length) return;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr);
  const ctx = canvas.getContext('2d'); ctx.scale(dpr,dpr);
  const max = canvas.id === 'marks-chart' ? 100 : Math.max(1,...entries.map(e=>e[1]));
  const left = Math.min(w*.42, 135), gap = h / entries.length;
  ctx.font = '12px system-ui'; ctx.textBaseline = 'middle';
  entries.forEach(([label, value], i) => {
    const y = gap*i+gap/2, barH = Math.min(22,gap*.6), barW = Math.max(0,w-left-44);
    ctx.fillStyle='#344d60'; ctx.fillText(label.length>18 ? label.slice(0,17)+'…' : label, 0, y, left-8);
    ctx.fillStyle='#e5edf2'; ctx.fillRect(left,y-barH/2,barW,barH);
    ctx.fillStyle='#176b87'; ctx.fillRect(left,y-barH/2,barW*value/max,barH);
    ctx.fillStyle='#172b3a'; ctx.fillText(String(value)+(canvas.id==='marks-chart'?'%':''),left+barW+5,y);
  });
}
const charts = document.querySelectorAll('canvas[data-chart]');
charts.forEach(draw); window.addEventListener('resize',()=>charts.forEach(draw));
