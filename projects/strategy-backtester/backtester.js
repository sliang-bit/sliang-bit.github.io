// Charts and the small in-browser backtest on this page. RESULTS comes from results.js.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const $ = (id) => document.getElementById(id);
  const percent = (v, digits = 0) => (v < 0 ? '−' : '') + Math.abs(v * 100).toLocaleString(LOCALE, { minimumFractionDigits: digits, maximumFractionDigits: digits }) + '%';
  const orDash = (show) => (v) => v == null ? '–' : show(v);
  const signed = (v) => (v > 0 ? '+' : '') + percent(v);
  const dollars = (v) => '$' + Math.round(v).toLocaleString('en-US');
  const short = (v) => v >= 1e6 ? '$' + v / 1e6 + 'M' : '$' + v / 1e3 + 'K';

  function el(tag, attributes, parent) {
    const node = document.createElementNS(NS, tag);
    for (const k in attributes) node.setAttribute(k, attributes[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function label(parent, x, y, words, attributes) {
    el('text', { x, y, ...attributes }, parent).textContent = words;
  }
  const path = (values, x, y) => values.map((v, i) => v == null ? '' : `${i && values[i - 1] != null ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');

  // ---- The backtest: one stock, all in or all out ----
  // Same order of events as the Python engine: a decision at one close trades at the next open.
  const WARMUP = 200, DAYS = 750;  // the averages need earlier prices; then about three years of trading

  function madeUpPrices(random) {
    const normal = () => Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random());
    const open = [], close = [];
    let last = 100;
    for (let i = 0; i < WARMUP + DAYS; i++) {
      open.push(last * Math.exp(0.005 * normal()));          // overnight move
      last = open[i] * Math.exp(0.0003 + 0.0145 * normal()); // move during the day
      close.push(last);
    }
    return { open, close };
  }
  function average(values, days) {
    let sum = 0;
    return values.map((v, i) => {
      sum += v - (i >= days ? values[i - days] : 0);
      return i >= days - 1 ? sum / days : null;
    });
  }
  function backtest({ open, close }, fast, slow, cost) {
    const quick = average(close, fast), steady = average(close, slow), orders = [];
    let cash = 1, shares = 0;
    for (let i = WARMUP; i < close.length; i++) {
      const own = quick[i - 1] > steady[i - 1];
      if (own && !shares) { shares = cash / (open[i] * (1 + cost)); cash = 0; orders.push({ i, side: 'buy' }); }
      if (!own && shares) { cash = shares * open[i] * (1 - cost); shares = 0; orders.push({ i, side: 'sell' }); }
    }
    const end = close[close.length - 1];
    return { quick, steady, orders, result: cash + shares * end - 1, hold: end / (open[WARMUP] * (1 + cost)) - 1 };
  }
  function generator(seed) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647; }

  const OTHERS = Array.from({ length: 200 }, (_, i) => madeUpPrices(generator(1000 + i * 7919)));
  let seed = 2026, prices = madeUpPrices(generator(seed));

  function drawDemo() {
    const fast = +$('k-fast').value, slow = +$('k-slow').value, cost = +$('k-cost').value / 100;
    for (const id of ['k-fast', 'k-slow', 'k-cost']) {
      const k = $(id);
      k.style.setProperty('--fill', (k.value - k.min) / (k.max - k.min) * 100 + '%');
    }
    $('o-fast').textContent = t('{0} days', fast);
    $('o-slow').textContent = t('{0} days', slow);
    $('o-cost').textContent = percent(cost, 2);

    const run = backtest(prices, fast, slow, cost);
    $('r-strategy').textContent = signed(run.result);
    $('r-hold').textContent = signed(run.hold);
    $('r-orders').textContent = run.orders.length;
    const wins = OTHERS.filter((p) => { const r = backtest(p, fast, slow, cost); return r.result > r.hold; }).length;
    $('luck').textContent = t('On 200 other sets of made-up prices, these settings beat buying and holding {0} times. These prices are random, so a good result here is luck. That is why one good backtest proves little.', wins);

    const host = $('c-demo');
    host.replaceChildren();
    const W = 660, H = 300, m = { t: 10, r: 8, b: 26, l: 44 };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': t('Made-up price with its two averages and the days the strategy bought and sold') }, host);
    const part = (values) => values.slice(WARMUP);
    const shown = [part(prices.close), part(run.quick), part(run.steady)];
    const low = Math.min(...shown.flat()) * 0.96, high = Math.max(...shown.flat()) * 1.04;
    const x = (i) => m.l + i / (DAYS - 1) * (W - m.l - m.r);
    const y = (v) => m.t + (high - v) / (high - low) * (H - m.t - m.b);
    const step = [5, 10, 20, 25, 50, 100, 200].find((s) => (high - low) / s <= 5) || 500;
    for (let v = Math.ceil(low / step) * step; v <= high; v += step) {
      el('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: 'gridline' }, svg);
      label(svg, m.l - 6, y(v) + 4, '$' + v, { 'text-anchor': 'end' });
    }
    [1, 2, 3].forEach((n) => label(svg, x((n - 0.5) * 250), H - 6, t('Year {0}', n), { 'text-anchor': 'middle' }));
    const colors = [['var(--hold)', 1.2, 0.7], ['var(--series-1)', 2, 1], ['var(--series-2)', 2, 1]];
    shown.forEach((values, n) => el('path', { d: path(values, x, y), fill: 'none', stroke: colors[n][0], 'stroke-width': colors[n][1], opacity: colors[n][2], 'stroke-linejoin': 'round' }, svg));
    for (const { i, side } of run.orders) {
      const cx = x(i - WARMUP), cy = y(prices.open[i]), d = side === 'buy' ? 1 : -1;
      const mark = el('path', { d: `M${cx},${cy - 7 * d}l7,${13 * d}h-14Z`, fill: `var(--${side})`, stroke: 'var(--surface-1)', 'stroke-width': 2, 'paint-order': 'stroke' }, svg);
      el('title', {}, mark).textContent = side === 'buy' ? t('Buy') : t('Sell');
    }
  }
  for (const id of ['k-fast', 'k-slow', 'k-cost']) $(id).addEventListener('input', drawDemo);
  $('again').addEventListener('click', () => { prices = madeUpPrices(generator(++seed * 7)); drawDemo(); });

  // ---- Results on real prices ----
  const ROWS = [
    ['total', t('Total return'), '', (v) => percent(v)],
    ['cagr', t('Return per year'), '', (v) => percent(v, 1)],
    ['vol', t('Volatility'), t('How much returns swing in a year'), (v) => percent(v, 1)],
    ['sharpe', t('Sharpe ratio'), t('Return per unit of volatility'), (v) => v.toFixed(2)],
    ['drawdown', t('Worst drawdown'), t('Largest fall from a peak'), (v) => percent(v)],
    ['turnover', t('Turnover per year'), t('Share of the portfolio traded'), orDash((v) => percent(v))],
  ];
  const TITLES = { sma: t('Moving-average crossover'), momentum: t('Monthly momentum'), ridge: t('Ridge regression'), lightgbm: t('LightGBM') };
  const FIRST_YEAR = 2016;

  function monthName(i, style) {
    return new Date(Date.UTC(FIRST_YEAR, i, 1)).toLocaleDateString(LOCALE, { timeZone: 'UTC', year: 'numeric', month: style });
  }

  function drawRun(key) {
    const run = RESULTS[key], hold = RESULTS.hold;
    document.querySelectorAll('.choices button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.run === key));
    $('run-title').textContent = TITLES[key];

    $('run-stats').replaceChildren(...ROWS.map(([field, name, hint, show]) => {
      const row = document.createElement('tr');
      const head = row.insertCell();
      head.textContent = name;
      if (hint) { const small = document.createElement('span'); small.className = 'hint'; small.textContent = hint; head.append(small); }
      for (const result of [run, hold, RESULTS.market]) row.insertCell().textContent = show(result[field]);
      return row;
    }));

    const last = run.months.length - 1;
    const ends = [dollars(run.months[last]), dollars(hold.months[last])];
    $('run-reading').textContent = {
      sma: t('It ended with {0}, against {1} for buying and holding. It fell less at its worst, but it spent about a third of the money sitting in cash while prices rose.', ...ends),
      momentum: t('It ended with {0}, against {1} for buying and holding. This simple rule did better than both models here. The number is too good to believe, for the reasons below.', ...ends),
      ridge: t('It ended with {0}, against {1} for buying and holding, but at one point it had lost almost half its value. A high number like this is not proof that the model works, as the score below shows.', ...ends),
      lightgbm: t('It ended with {0}, against {1} for buying and holding, with a deeper fall on the way. It beat ridge regression here, but its predictions were not measurably better.', ...ends),
    }[key];

    const host = $('c-equity');
    host.replaceChildren();
    const W = 600, H = 330, m = { t: 10, r: 14, b: 28, l: 52 };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': TITLES[key], tabindex: 0 }, host);
    // One scale for both strategies, so switching between them is a fair comparison.
    const low = Math.log(70000), high = Math.log(3.6e6);
    const x = (i) => m.l + i / last * (W - m.l - m.r);
    const y = (v) => m.t + (high - Math.log(v)) / (high - low) * (H - m.t - m.b);
    for (const v of [1e5, 2e5, 5e5, 1e6, 2e6]) {
      el('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: 'gridline' }, svg);
      label(svg, m.l - 6, y(v) + 4, short(v), { 'text-anchor': 'end' });
    }
    for (let year = FIRST_YEAR; year <= 2026; year += 2) label(svg, Math.max(x((year - FIRST_YEAR) * 12), m.l + 14), H - 6, year, { 'text-anchor': 'middle' });
    el('path', { d: path(hold.months, x, y), fill: 'none', stroke: 'var(--hold)', 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
    el('path', { d: path(run.months, x, y), fill: 'none', stroke: 'var(--series-1)', 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);

    const cross = el('line', { y1: m.t, y2: H - m.b, class: 'zero', visibility: 'hidden' }, svg);
    const tip = document.createElement('div');
    tip.className = 'tooltip';
    host.append(tip);
    let at = last;
    function point(i) {
      at = Math.max(0, Math.min(last, i));
      cross.setAttribute('x1', x(at)); cross.setAttribute('x2', x(at)); cross.setAttribute('visibility', 'visible');
      const title = document.createElement('span');
      title.textContent = monthName(at, 'long');
      tip.replaceChildren(title, ...[['k-fast', run.months[at], t('Strategy')], ['k-hold', hold.months[at], t('Buy and hold')]].map(([color, value, name]) => {
        const row = document.createElement('div'); row.className = 'row';
        const mark = document.createElement('i'); mark.className = 'key ' + color;
        const amount = document.createElement('strong'); amount.textContent = dollars(value);
        row.append(mark, amount, name);
        return row;
      }));
      tip.classList.add('on');
      const px = x(at) / W * host.clientWidth;
      tip.style.left = (px + 14 + tip.offsetWidth > host.clientWidth ? px - tip.offsetWidth - 14 : px + 14) + 'px';
      tip.style.top = '12px';
    }
    const hide = () => { tip.classList.remove('on'); cross.setAttribute('visibility', 'hidden'); };
    svg.addEventListener('pointermove', (e) => {
      const box = svg.getBoundingClientRect();
      point(Math.round(((e.clientX - box.left) / box.width * W - m.l) / (W - m.l - m.r) * last));
    });
    svg.addEventListener('pointerleave', hide);
    svg.addEventListener('blur', hide);
    svg.addEventListener('focus', () => { if (svg.matches(':focus-visible')) point(at); });
    svg.addEventListener('keydown', (e) => {
      const move = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (move) { e.preventDefault(); point(at + move); }
    });

    const details = document.createElement('details');
    details.className = 'table-view';
    const summary = document.createElement('summary');
    summary.textContent = t('Show as table');
    const box = document.createElement('div'); box.className = 'table-wrap';
    const table = document.createElement('table');
    const addRow = (cells, tag) => {
      const row = document.createElement('tr');
      for (const c of cells) { const cell = document.createElement(tag); cell.textContent = c; row.append(cell); }
      table.append(row);
    };
    addRow([t('End of'), t('Strategy'), t('Buy and hold')], 'th');
    run.months.forEach((v, i) => { if (i % 12 === 11) addRow([i === last ? monthName(i, 'short') : FIRST_YEAR + (i - 11) / 12, dollars(v), dollars(hold.months[i])], 'td'); });
    box.append(table); details.append(summary, box); host.append(details);
  }
  document.querySelectorAll('.choices button').forEach((b) => b.addEventListener('click', () => drawRun(b.dataset.run)));

  // ---- Which years the models learn from, and which they predict ----
  function drawWalk() {
    const W = 480, H = 268, m = { t: 4, r: 4, b: 24, l: 4 }, years = 14, first = 2013;
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': t('Each row is one January from 2016 to 2026: the models learn from every year since 2013 and predict the year that follows') }, $('c-walk'));
    const x = (year) => m.l + (year - first) / years * (W - m.l - m.r), row = (H - m.t - m.b) / 11;
    for (let year = 2016; year <= 2026; year++) {
      const y = m.t + (year - 2016) * row;
      el('rect', { x: x(first), y: y + 3, width: x(year) - x(first) - 2, height: row - 7, rx: 3, fill: 'var(--bar)' }, svg);
      el('rect', { x: x(year), y: y + 3, width: x(year + 1) - x(year), height: row - 7, rx: 3, fill: 'var(--series-1)' }, svg);
    }
    for (let year = first; year <= 2026; year += 2) label(svg, (x(year) + x(year + 1)) / 2, H - 6, year, { 'text-anchor': 'middle' });
  }

  drawWalk();
  drawDemo();
  drawRun('sma');
})();
