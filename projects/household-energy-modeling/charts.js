// Small dependency-free SVG charts for the project page.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const COOLING = { name: t('Cooling'), color: 'var(--series-1)' };
  const TOTAL = { name: t('Total'), color: 'var(--series-2)' };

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
  function svgIn(host, W, H) {
    return el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': t(host.parentNode.querySelector('h3').textContent) }, host);
  }
  // Bar anchored to x0 with the far end rounded; works in both directions.
  function hbarPath(x0, x1, y, h, r) {
    const dir = x1 >= x0 ? 1 : -1;
    r = Math.min(r, h / 2, Math.abs(x1 - x0));
    const inner = x1 - dir * r;
    return `M${x0},${y}H${inner}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${inner},${y + h}H${x0}Z`;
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
        let x = evt.clientX - r.left + 14;
        if (x + tip.offsetWidth > r.width) x = Math.max(0, evt.clientX - r.left - tip.offsetWidth - 14);
        tip.style.left = x + 'px';
        tip.style.top = evt.clientY - r.top + 14 + 'px';
      },
      hide() { tip.classList.remove('on'); },
    };
  }
  function tableView(host, catLabel, cats, series, fmt) {
    const d = document.createElement('details');
    d.className = 'table-view';
    d.innerHTML = `<summary>${t('Show as table')}</summary><div class="table-wrap"><table><thead><tr><th>${catLabel}</th>` +
      series.map(s => `<th>${s.name}</th>`).join('') + '</tr></thead><tbody>' +
      cats.map((c, i) => `<tr><td>${c}</td>` + series.map(s => `<td>${fmt(s.values[i])}</td>`).join('') + '</tr>').join('') +
      '</tbody></table></div>';
    host.parentNode.appendChild(d);
  }

  // ---------- Horizontal bars: one or more series, negatives allowed ----------
  function hBars(id, catLabel, cats, series, fmt, left) {
    const host = document.getElementById(id);
    const bh = 14, gap = 2, W = 480;
    const rowH = series.length * (bh + gap) + (series.length > 1 ? 14 : 8);
    const m = { t: 4, r: 58, b: 4, l: left || 150 };
    const H = m.t + m.b + rowH * cats.length;
    const svg = svgIn(host, W, H);
    const all = series.flatMap(s => s.values);
    const max = Math.max(0, ...all), min = Math.min(0, ...all);
    const plotL = min < 0 ? m.l + 48 : m.l;           // room for labels on negative bars
    const x = v => plotL + (v - min) / (max - min) * (W - m.r - plotL);
    const tip = makeTooltip(host);
    cats.forEach((c, i) => {
      const y0 = m.t + rowH * i + (rowH - series.length * (bh + gap) + gap) / 2;
      const mid = m.t + rowH * i + rowH / 2;
      text(svg, m.l - 10, mid + 4, c, { 'text-anchor': 'end' });
      series.forEach((s, j) => {
        const v = s.values[i], by = y0 + j * (bh + gap);
        el('path', { d: hbarPath(x(0), x(v), by, bh, 4), fill: s.color }, svg);
        text(svg, v < 0 ? x(v) - 6 : x(v) + 6, by + bh - 3, fmt(v), { class: 'val', 'text-anchor': v < 0 ? 'end' : 'start' });
      });
      const hit = el('rect', { x: 0, y: m.t + rowH * i, width: W, height: rowH, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', e => tip.show(`<b>${c}</b>` + series.map(s =>
        `<div class="row"><i class="swatch" style="background:${s.color}"></i>${s.name}: ${fmt(s.values[i])}</div>`).join(''), e));
      hit.addEventListener('mouseleave', () => tip.hide());
    });
    el('line', { x1: x(0), x2: x(0), y1: m.t, y2: H - m.b, class: 'zero' }, svg);
    tableView(host, catLabel, cats, series, fmt);
  }

  // ---------- Actual vs. predicted scatter ----------
  function scatter(id, points, color, lo, hi, step) {
    const host = document.getElementById(id);
    const W = 480, H = 400, m = { t: 10, r: 14, b: 44, l: 52 };
    const svg = svgIn(host, W, H);
    const x = v => m.l + (v - lo) / (hi - lo) * (W - m.l - m.r);
    const y = v => H - m.b - (v - lo) / (hi - lo) * (H - m.t - m.b);
    const k = v => v === 0 ? '0' : (v < 0 ? '−' : '') + (LANG === 'zh' ? Math.abs(v) / 10000 + '万' : Math.abs(v) / 1000 + 'k');
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
      el('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: 'gridline' }, svg);
      text(svg, m.l - 6, y(v) + 4, k(v), { 'text-anchor': 'end' });
      text(svg, x(v), H - m.b + 16, k(v), { 'text-anchor': 'middle' });
    }
    text(svg, (m.l + W - m.r) / 2, H - 6, t('Actual kWh per year'), { 'text-anchor': 'middle' });
    text(svg, 12, (m.t + H - m.b) / 2, t('Predicted kWh per year'), { 'text-anchor': 'middle', transform: `rotate(-90 12 ${(m.t + H - m.b) / 2})` });
    // Dots are zero-length round strokes, split over a few translucent paths so dense areas look darker.
    const LAYERS = 12;
    for (let l = 0; l < LAYERS; l++) {
      el('path', {
        d: points.filter((_, i) => i % LAYERS === l).map(p => `M${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}h0`).join(''),
        stroke: color, 'stroke-width': 4, 'stroke-linecap': 'round', opacity: 0.4, fill: 'none',
      }, svg);
    }
    el('line', { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: 'var(--text-primary)', 'stroke-width': 1.5 }, svg);
    text(svg, x(hi) - 74, y(hi) + 20, t('Perfect'), { class: 'val', 'text-anchor': 'middle' });
    text(svg, x(hi) - 74, y(hi) + 34, t('prediction'), { class: 'val', 'text-anchor': 'middle' });
    const ring = el('circle', { r: 5, fill: color, stroke: 'var(--surface-1)', 'stroke-width': 2, visibility: 'hidden' }, svg);
    const tip = makeTooltip(host);
    const hit = el('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' }, svg);
    const hide = () => { tip.hide(); ring.setAttribute('visibility', 'hidden'); };
    hit.addEventListener('mouseleave', hide);
    hit.addEventListener('mousemove', e => {
      const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
      let best = null, bd = 400;
      points.forEach(q => { const d = (x(q[0]) - p.x) ** 2 + (y(q[1]) - p.y) ** 2; if (d < bd) { bd = d; best = q; } });
      if (!best) return hide();
      ring.setAttribute('cx', x(best[0])); ring.setAttribute('cy', y(best[1])); ring.setAttribute('visibility', 'visible');
      tip.show(`<b>${t('One test home')}</b><div class="row">${t('Actual')}: ${kwh(best[0])} kWh</div><div class="row">${t('Predicted')}: ${kwh(best[1])} kWh</div>`, e);
    });
  }

  const kwh = v => v.toLocaleString('en-US').replace('-', '−');
  const r2 = v => v.toFixed(2);
  const share = v => v.toFixed(1) + '%';
  const signed = v => (v >= 0.05 ? '+' : v <= -0.05 ? '−' : '') + Math.abs(v).toFixed(1) + '%';

  hBars('c-types', t('Home type'), ['Single-family detached', 'Mobile home', 'Single-family attached', 'Multi-unit'].map(t), [
    { ...COOLING, values: [7510, 3321, 3674, 2386] },
    { ...TOTAL, values: [20070, 13784, 12193, 8474] },
  ], kwh);

  hBars('c-models', t('Model'),
    ['Light gradient boosting', 'Gradient boosting', 'Random forest', 'Neural network', 'Hist gradient boosting', 'Linear regression', 'k-nearest neighbors'].map(t), [
      { ...COOLING, values: [0.646, 0.644, 0.622, 0.606, 0.568, 0.553, 0.499] },
      { ...TOTAL, values: [0.729, 0.723, 0.680, 0.704, 0.666, 0.660, 0.604] },
    ], r2);

  scatter('c-scatter-cooling', PREDICTIONS.cooling, COOLING.color, -2500, 17600, 5000);
  scatter('c-scatter-total', PREDICTIONS.total, TOTAL.color, -10000, 42000, 10000);

  hBars('c-imp-cooling', t('Variable'),
    ['Building type', 'Cooling system type', 'Floor area', 'Income', 'Number of stories', 'Heating system type', 'Occupants', 'Construction decade'].map(t),
    [{ ...COOLING, name: t('Importance'), values: [25.1, 22.4, 13.9, 6.1, 4.7, 3.9, 3.4, 3.1] }], share);
  hBars('c-imp-total', t('Variable'),
    ['Floor area', 'Occupants', 'Construction decade', 'Heating setpoint', 'Cooling setpoint', 'Cooling system type', 'Income', 'Water heater type'].map(t),
    [{ ...TOTAL, name: t('Importance'), values: [10.8, 10.0, 9.2, 8.6, 7.2, 6.2, 6.1, 5.5] }], share);

  // Test MSE of the 32-16 neural network after dropping one variable, from the experiment log.
  const BASE = 8324749.18;
  const ablation = [
    ['Cooling system type', 12349908.13], ['Building type', 10122118.98], ['Floor area', 9536797.95],
    ['Number of stories', 9139297.76], ['Clothes dryer', 8862891.53], ['Heating fuel', 8838215.89],
    ['Occupants', 8472087.19], ['Cooling efficiency', 8462230.31], ['Lighting', 8423032.80],
    ['Heating setpoint', 8412200.64], ['Cooking range', 8393310.28], ['Extra refrigerator', 8377625.91],
    ['Construction decade', 8323690.44], ['Cooling setpoint', 8248895.69], ['Income', 8154796.64],
    ['Pool', 7976255.54], ['Water heater type', 7836641.80], ['Heating system type', 7774382.97],
  ];
  hBars('c-ablation', t('Variable removed'), ablation.map(a => t(a[0])),
    [{ ...COOLING, name: t('Change in error'), values: ablation.map(a => (a[1] / BASE - 1) * 100) }], signed);
})();
