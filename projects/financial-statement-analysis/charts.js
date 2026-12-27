// Small dependency-free SVG charts for the project page.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const SERIES = [
    { key: 'dal', name: 'Delta', color: 'var(--series-1)' },
    { key: 'aal', name: 'American', color: 'var(--series-2)' },
  ];

  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function text(parent, x, y, str, attrs) {
    const t = el('text', Object.assign({ x, y }, attrs || {}), parent);
    t.textContent = str;
    return t;
  }
  function niceTicks(min, max, count) {
    const span = max - min || 1;
    const step0 = span / count;
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => span / s <= count) || mag * 10;
    const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step;
    const out = [];
    for (let v = lo; v <= hi + step / 2; v += step) out.push(+v.toFixed(6));
    return out;
  }
  // Rounded top (or bottom for negatives) bar anchored to the baseline.
  function barPath(x, w, y0, y1, r) {
    const up = y1 < y0;
    const h = Math.abs(y1 - y0);
    r = Math.min(r, w / 2, h);
    if (up) return `M${x},${y0}V${y1 + r}Q${x},${y1} ${x + r},${y1}H${x + w - r}Q${x + w},${y1} ${x + w},${y1 + r}V${y0}Z`;
    return `M${x},${y0}V${y1 - r}Q${x},${y1} ${x + r},${y1}H${x + w - r}Q${x + w},${y1} ${x + w},${y1 - r}V${y0}Z`;
  }
  function hbarPath(x0, x1, y, h, r) {
    const right = x1 >= x0;
    const w = Math.abs(x1 - x0);
    r = Math.min(r, h / 2, w);
    if (right) return `M${x0},${y}H${x1 - r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 - r},${y + h}H${x0}Z`;
    return `M${x0},${y}H${x1 + r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 + r},${y + h}H${x0}Z`;
  }

  function makeTooltip(host) {
    const tip = document.createElement('div');
    tip.className = 'tooltip';
    host.appendChild(tip);
    return {
      show(html, evt) {
        tip.innerHTML = html;
        tip.classList.add('on');
        const r = host.getBoundingClientRect();
        let x = evt.clientX - r.left + 14, y = evt.clientY - r.top + 14;
        const tw = tip.offsetWidth;
        if (x + tw > r.width) x = evt.clientX - r.left - tw - 14;
        tip.style.left = x + 'px';
        tip.style.top = y + 'px';
      },
      hide() { tip.classList.remove('on'); },
    };
  }
  function tipHtml(title, rows, fmt) {
    return `<b>${title}</b>` + SERIES.map(s =>
      `<div class="row"><i class="swatch sw-${s.key}"></i>${s.name}: ${fmt(rows[s.key])}</div>`).join('');
  }
  function tableView(host, cats, data, fmt, catLabel) {
    const d = document.createElement('details');
    d.className = 'table-view';
    d.innerHTML = `<summary>Show as table</summary><div class="table-wrap"><table><thead><tr><th>${catLabel}</th>` +
      SERIES.map(s => `<th>${s.name}</th>`).join('') + '</tr></thead><tbody>' +
      cats.map((c, i) => `<tr><td>${c}</td>` + SERIES.map(s => `<td>${fmt(data[s.key][i])}</td>`).join('') + '</tr>').join('') +
      '</tbody></table></div>';
    host.parentNode.appendChild(d);
  }

  // ---------- Line chart ----------
  function lineChart(id, cats, data, fmt, axisFmt, yMin, yMax) {
    const host = document.getElementById(id);
    const W = 480, H = 260, m = { t: 16, r: 70, b: 30, l: 40 };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': host.parentNode.querySelector('h3').textContent }, host);
    const ticks = niceTicks(yMin, yMax, 5);
    const lo = ticks[0], hi = ticks[ticks.length - 1];
    const x = i => m.l + 20 + i * (W - m.l - m.r - 40) / (cats.length - 1);
    const y = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
    ticks.forEach(t => {
      el('line', { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), class: t === 0 ? 'zero' : 'gridline' }, svg);
      text(svg, m.l - 6, y(t) + 4, axisFmt(t), { 'text-anchor': 'end' });
    });
    cats.forEach((c, i) => text(svg, x(i), H - 8, c, { 'text-anchor': 'middle' }));
    const cross = el('line', { y1: m.t, y2: H - m.b, class: 'gridline', 'stroke-dasharray': '3 3', visibility: 'hidden' }, svg);
    SERIES.forEach(s => {
      const pts = data[s.key].map((v, i) => `${x(i)},${y(v)}`).join(' ');
      el('polyline', { points: pts, fill: 'none', stroke: s.color, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
      data[s.key].forEach((v, i) => el('circle', { cx: x(i), cy: y(v), r: 4, fill: s.color, stroke: 'var(--surface-1)', 'stroke-width': 2 }, svg));
      const last = data[s.key].length - 1;
      text(svg, x(last) + 10, y(data[s.key][last]) + 4, `${s.name} ${fmt(data[s.key][last])}`, { class: 'val' });
    });
    const tip = makeTooltip(host);
    const hit = el('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' }, svg);
    hit.addEventListener('mousemove', e => {
      const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY;
      const lp = p.matrixTransform(svg.getScreenCTM().inverse());
      let best = 0;
      cats.forEach((_, i) => { if (Math.abs(x(i) - lp.x) < Math.abs(x(best) - lp.x)) best = i; });
      cross.setAttribute('x1', x(best)); cross.setAttribute('x2', x(best)); cross.setAttribute('visibility', 'visible');
      tip.show(tipHtml(cats[best], { dal: data.dal[best], aal: data.aal[best] }, fmt), e);
    });
    hit.addEventListener('mouseleave', () => { tip.hide(); cross.setAttribute('visibility', 'hidden'); });
    tableView(host, cats, data, fmt, 'Year');
  }

  // ---------- Grouped vertical bars (supports negatives) ----------
  function groupedBars(id, cats, data, fmt, axisFmt) {
    const host = document.getElementById(id);
    const W = 480, H = 260, m = { t: 22, r: 10, b: 30, l: 52 };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': host.parentNode.querySelector('h3').textContent }, host);
    const all = SERIES.flatMap(s => data[s.key]);
    const ticks = niceTicks(Math.min(0, ...all), Math.max(0, ...all), 5);
    const lo = ticks[0], hi = ticks[ticks.length - 1];
    const y = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
    ticks.forEach(t => {
      el('line', { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), class: t === 0 ? 'zero' : 'gridline' }, svg);
      text(svg, m.l - 6, y(t) + 4, axisFmt(t), { 'text-anchor': 'end' });
    });
    const band = (W - m.l - m.r) / cats.length;
    const bw = Math.min(36, band * 0.3), gap = 2;
    const tip = makeTooltip(host);
    cats.forEach((c, i) => {
      const cx = m.l + band * i + band / 2;
      text(svg, cx, H - 8, c, { 'text-anchor': 'middle' });
      SERIES.forEach((s, j) => {
        const v = data[s.key][i];
        const bx = cx - bw - gap / 2 + j * (bw + gap);
        el('path', { d: barPath(bx, bw, y(0), y(v), 4), fill: s.color }, svg);
        text(svg, bx + bw / 2, v >= 0 ? y(v) - 6 : y(v) + 14, fmt(v), { 'text-anchor': 'middle', class: 'val', 'font-size': 11 });
      });
      const hit = el('rect', { x: m.l + band * i, y: m.t, width: band, height: H - m.t - m.b, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', e => tip.show(tipHtml(c, { dal: data.dal[i], aal: data.aal[i] }, fmt), e));
      hit.addEventListener('mouseleave', () => tip.hide());
    });
    tableView(host, cats, data, fmt, 'Year');
  }

  // ---------- Grouped horizontal bars ----------
  function hBars(id, cats, data, fmt) {
    const host = document.getElementById(id);
    const rowH = 46, W = 480, m = { t: 6, r: 52, b: 6, l: 150 };
    const H = m.t + m.b + rowH * cats.length;
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': host.parentNode.querySelector('h3').textContent }, host);
    const max = Math.max(...SERIES.flatMap(s => data[s.key]));
    const x = v => m.l + v / max * (W - m.l - m.r);
    const bh = 14, gap = 2;
    const tip = makeTooltip(host);
    el('line', { x1: m.l, x2: m.l, y1: m.t, y2: H - m.b, class: 'zero' }, svg);
    cats.forEach((c, i) => {
      const y0 = m.t + rowH * i + (rowH - (bh * 2 + gap)) / 2;
      text(svg, m.l - 10, y0 + bh + 4, c, { 'text-anchor': 'end' });
      SERIES.forEach((s, j) => {
        const v = data[s.key][i];
        const by = y0 + j * (bh + gap);
        el('path', { d: hbarPath(m.l, x(v), by, bh, 4), fill: s.color }, svg);
        text(svg, x(v) + 6, by + bh - 3, fmt(v), { class: 'val', 'font-size': 11 });
      });
      const hit = el('rect', { x: 0, y: m.t + rowH * i, width: W, height: rowH, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', e => tip.show(tipHtml(c, { dal: data.dal[i], aal: data.aal[i] }, fmt), e));
      hit.addEventListener('mouseleave', () => tip.hide());
    });
    tableView(host, cats, data, fmt, 'Metric');
  }

  const years = ['2023', '2024', '2025'];
  const pct = v => v.toFixed(2) + '%';
  lineChart('c-opmargin', years,
    { dal: [9.51, 9.73, 9.19], aal: [5.75, 4.82, 2.69] }, pct, v => v + '%', 0, 12);

  const money = v => (v < 0 ? '−$' : '$') + (Math.abs(v) / 1000).toFixed(1) + 'B';
  groupedBars('c-fcf', years,
    { dal: [1141, 2885, 3843], aal: [1207, 1300, -680] }, money,
    v => (v < 0 ? '−' : '') + '$' + (Math.abs(v) / 1000) + 'B');

  hBars('c-unit',
    ['Passenger revenue (PRASM)', 'Total revenue (TRASM, adj.)', 'Non-fuel cost (CASM-Ex)', 'Unit operating spread'],
    { dal: [17.37, 19.56, 13.86, 1.95], aal: [16.58, 18.25, 14.12, 0.49] }, v => v.toFixed(2) + '¢');

  hBars('c-costs',
    ['Salaries & benefits', 'Aircraft fuel', 'Regional carriers', 'Maintenance', 'Landing fees & rent', 'Depreciation'],
    { dal: [27.65, 15.50, 4.03, 3.84, 5.62, 3.86], aal: [32.15, 19.62, 9.97, 7.04, 6.36, 3.46] }, pct);
})();
