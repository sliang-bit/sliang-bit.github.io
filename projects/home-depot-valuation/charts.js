// Small dependency-free SVG charts for the Home Depot valuation page.
// Figures come from the project's hd_valuation/outputs/*.csv and assumptions.yaml.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const PRICE = 339.01;
  const MODEL = 'var(--series-1)', MARKET = 'var(--series-2)';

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
  function chart(id, W, H) {
    const host = document.getElementById(id);
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': t(host.parentNode.querySelector('h3').textContent) }, host);
    const tip = document.createElement('div');
    tip.className = 'tooltip';
    host.appendChild(tip);
    return {
      host, svg,
      show(html, evt) {
        tip.innerHTML = html;
        tip.classList.add('on');
        const r = host.getBoundingClientRect();
        let x = evt.clientX - r.left + 14;
        if (x + tip.offsetWidth > r.width) x = Math.max(0, evt.clientX - r.left - tip.offsetWidth - 14);
        tip.style.left = x + 'px';
        tip.style.top = (evt.clientY - r.top + 14) + 'px';
      },
      hide() { tip.classList.remove('on'); },
    };
  }
  function tableView(host, head, rows) {
    const d = document.createElement('details');
    d.className = 'table-view';
    d.innerHTML = `<summary>${t('Show as table')}</summary>` + '<div class="table-wrap"><table><thead><tr>' +
      head.map(h => `<th>${h}</th>`).join('') + '</tr></thead><tbody>' +
      rows.map(r => '<tr>' + r.map(c => `<td>${c}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>';
    host.parentNode.appendChild(d);
  }
  const usd = v => '$' + v.toFixed(2);

  // ---------- Value ranges by method ----------
  (function () {
    const rows = [
      [t('Discount rate × growth grid'), 177.73, 321.15],
      [t('Bear to bull scenarios'), 192.20, 278.96],
      [t("Lowe's EV/EBITDA"), 264.34, 264.34],
      [t("Lowe's P/E"), 270.93, 270.93],
    ];
    const W = 480, H = 260, m = { t: 26, r: 16, b: 30, l: 172 };
    const c = chart('c-range', W, H), svg = c.svg;
    const x = v => m.l + (v - 150) / 200 * (W - m.l - m.r);
    const rowH = (H - m.t - m.b) / rows.length;
    [150, 200, 250, 300, 350].forEach(v => {
      el('line', { x1: x(v), x2: x(v), y1: m.t, y2: H - m.b, class: 'gridline' }, svg);
      text(svg, x(v), H - 10, '$' + v, { 'text-anchor': 'middle' });
    });
    rows.forEach(([name, lo, hi], i) => {
      const cy = m.t + rowH * (i + 0.5);
      text(svg, m.l - 12, cy + 4, name, { 'text-anchor': 'end' });
      if (lo === hi) el('circle', { cx: x(lo), cy, r: 6, fill: MODEL }, svg);
      else el('rect', { x: x(lo), y: cy - 7, width: x(hi) - x(lo), height: 14, rx: 4, fill: MODEL }, svg);
      text(svg, (x(lo) + x(hi)) / 2, cy - 12, lo === hi ? '$' + lo.toFixed(0) : t('{0} to {1}', '$' + lo.toFixed(0), '$' + hi.toFixed(0)),
        { 'text-anchor': 'middle', class: 'val' });
      const hit = el('rect', { x: 0, y: m.t + rowH * i, width: W, height: rowH, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', e => c.show(`<b>${name}</b><div class="row">${lo === hi ? usd(lo) : t('{0} to {1}', usd(lo), usd(hi))}</div>` +
        `<div class="row"><i class="swatch sw-market"></i>${t('Price {0}', usd(PRICE))}</div>`, e));
      hit.addEventListener('mouseleave', c.hide);
    });
    el('line', { x1: x(PRICE), x2: x(PRICE), y1: m.t - 6, y2: H - m.b, stroke: MARKET, 'stroke-width': 2, 'pointer-events': 'none' }, svg);
    text(svg, x(PRICE) + 6, m.t - 12, t('Price {0}', usd(PRICE)), { 'text-anchor': 'end', class: 'val' });
    tableView(c.host, ['Method', 'Low', 'High'].map(t), rows.map(r => [r[0], usd(r[1]), usd(r[2])]));
  })();

  // ---------- Operating margin: actual, forecast, market-implied ----------
  (function () {
    const years = Array.from({ length: 15 }, (_, i) => 2021 + i);
    const revenue = [151157, 157403, 152669, 159514, 164683];
    const ebit = [23040, 24039, 21689, 21526, 20890];
    const forecast = [12.5, 12.5, 12.5, 12.5, 12.7, 12.8, 12.9, 13.0, 13.1, 13.2];
    const SHIFT = 5.2039; // reverse DCF: margin points added to every forecast year
    const model = ebit.map((e, i) => e / revenue[i] * 100).concat(forecast);
    const implied = years.map((_, i) => i < 5 ? null : model[i] + SHIFT);
    const W = 480, H = 260, m = { t: 16, r: 52, b: 30, l: 40 };
    const c = chart('c-margin', W, H), svg = c.svg;
    const x = i => m.l + 10 + i * (W - m.l - m.r - 20) / 14;
    const y = v => m.t + (20 - v) / 20 * (H - m.t - m.b);
    const pct = v => v.toFixed(1) + '%';
    [0, 5, 10, 15, 20].forEach(v => {
      el('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: v ? 'gridline' : 'zero' }, svg);
      text(svg, m.l - 6, y(v) + 4, v + '%', { 'text-anchor': 'end' });
    });
    [0, 4, 9, 14].forEach(i => text(svg, x(i), H - 8, years[i], { 'text-anchor': 'middle' }));
    el('line', { x1: x(4.5), x2: x(4.5), y1: m.t, y2: H - m.b, class: 'zero', 'stroke-dasharray': '3 3' }, svg);
    text(svg, x(4.5) - 6, H - m.b - 8, t('Actual'), { 'text-anchor': 'end' });
    text(svg, x(4.5) + 6, H - m.b - 8, t('Forecast'));
    const line = (vals, color) => {
      const pts = vals.map((v, i) => v === null ? null : `${x(i)},${y(v)}`).filter(Boolean);
      el('polyline', { points: pts.join(' '), fill: 'none', stroke: color, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
      el('circle', { cx: x(14), cy: y(vals[14]), r: 4, fill: color, stroke: 'var(--surface-1)', 'stroke-width': 2 }, svg);
      text(svg, x(14) + 9, y(vals[14]) + 4, pct(vals[14]), { class: 'val' });
    };
    line(model, MODEL);
    line(implied, MARKET);
    const cross = el('line', { y1: m.t, y2: H - m.b, class: 'zero', visibility: 'hidden' }, svg);
    const hit = el('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' }, svg);
    hit.addEventListener('mousemove', e => {
      const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY;
      const px = p.matrixTransform(svg.getScreenCTM().inverse()).x;
      const i = Math.max(0, Math.min(14, Math.round((px - x(0)) / (x(1) - x(0)))));
      cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('visibility', 'visible');
      c.show(`<b>${t('Fiscal {0}', years[i])}</b><div class="row"><i class="swatch sw-model"></i>${i < 5 ? t('Actual') : t('My forecast')}: ${pct(model[i])}</div>` +
        (i < 5 ? '' : `<div class="row"><i class="swatch sw-market"></i>${t('Needed for price')}: ${pct(implied[i])}</div>`), e);
    });
    hit.addEventListener('mouseleave', () => { c.hide(); cross.setAttribute('visibility', 'hidden'); });
    tableView(c.host, ['Fiscal year', 'Actual / forecast', 'Needed for price'].map(t),
      years.map((yr, i) => [yr, pct(model[i]), implied[i] === null ? '—' : pct(implied[i])]));
  })();

  // ---------- Free cash flow bars ----------
  (function () {
    const fcf = [16360, 16897, 17278, 17752, 18589, 19296, 19990, 20669, 21329, 21967];
    const W = 480, H = 260, m = { t: 22, r: 10, b: 30, l: 44 };
    const c = chart('c-fcf', W, H), svg = c.svg;
    const y = v => m.t + (25000 - v) / 25000 * (H - m.t - m.b);
    const bn = v => billions(v / 1000, 1, true);
    [0, 5000, 10000, 15000, 20000, 25000].forEach(v => {
      el('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: v ? 'gridline' : 'zero' }, svg);
      text(svg, m.l - 6, y(v) + 4, billions(v / 1000, 0, true), { 'text-anchor': 'end' });
    });
    const band = (W - m.l - m.r) / fcf.length, bw = 24, r = 4;
    fcf.forEach((v, i) => {
      const cx = m.l + band * (i + 0.5), x0 = cx - bw / 2, x1 = cx + bw / 2;
      el('path', { d: `M${x0},${y(0)}V${y(v) + r}Q${x0},${y(v)} ${x0 + r},${y(v)}H${x1 - r}Q${x1},${y(v)} ${x1},${y(v) + r}V${y(0)}Z`, fill: MODEL }, svg);
      if (i === 0 || i === fcf.length - 1) text(svg, cx, y(v) - 6, bn(v), { 'text-anchor': 'middle', class: 'val' });
      text(svg, cx, H - 8, 2026 + i, { 'text-anchor': 'middle' });
      const hit = el('rect', { x: m.l + band * i, y: m.t, width: band, height: H - m.t - m.b, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', e => c.show(`<b>${t('Fiscal {0}', 2026 + i)}</b><div class="row">${bn(v)}</div>`, e));
      hit.addEventListener('mouseleave', c.hide);
    });
    tableView(c.host, ['Fiscal year', 'Free cash flow'].map(t), fcf.map((v, i) => [2026 + i, bn(v)]));
  })();

  // ---------- Sensitivity grid ----------
  (function () {
    const growth = ['1.5%', '2.0%', '2.5%', '3.0%', '3.5%'];
    const wacc = ['7.58%', '8.08%', '8.58%', '9.08%', '9.58%'];
    const v = [
      [254.71, 266.86, 281.39, 299.10, 321.15],
      [231.06, 240.65, 251.95, 265.47, 281.95],
      [210.77, 218.42, 227.33, 237.84, 250.42],
      [193.15, 199.33, 206.44, 214.73, 224.49],
      [177.73, 182.76, 188.49, 195.10, 202.79],
    ];
    const shade = n => Math.round(6 + (n - 177.73) / (321.15 - 177.73) * 44);
    document.getElementById('c-heat').innerHTML =
      '<thead><tr><th>WACC</th>' + growth.map(g => `<th>${g}</th>`).join('') + '</tr></thead><tbody>' +
      v.map((row, i) => `<tr><th scope="row">${wacc[i]}</th>` + row.map((n, j) =>
        `<td class="${i === 2 && j === 2 ? 'base' : ''}" title="${t('{0} discount rate, {1} growth: {2}', wacc[i], growth[j], usd(n))}" ` +
        `style="background:color-mix(in srgb, var(--series-1) ${shade(n)}%, var(--surface-1))">$${n.toFixed(0)}</td>`).join('') + '</tr>').join('') + '</tbody>';
  })();
})();
