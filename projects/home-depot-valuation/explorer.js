// "Try your own assumptions": the DCF from hd_valuation/src/hd_valuation/dcf.py, run in the browser.
//
// PSEUDOCODE
//   read the three sliders (each one is a shift, in percentage points, from my base case)
//   for each year t = 1..11 (11 = terminal year):
//       revenue_t = revenue_{t-1} * (1 + base growth_t + growth shift)
//       NOPAT_t   = revenue_t * (base margin_t + margin shift) * (1 - tax)
//       FCF_t     = NOPAT_t + D&A_t - capex_t - change in working capital_t
//   discount years 1..10 at the WACC (only the unelapsed part of fiscal 2026 counts)
//   terminal value = NOPAT_11 * (1 - g / RONIC) / (WACC - g), with g held at 2.5%
//   value per share = (PV of forecast + PV of terminal value - debt + cash) / shares
//
// Shifting growth and margin this way matches operating_grid() in analysis.py.
(function () {
  // Inputs from config/assumptions.yaml ($ millions). Update them here if the model changes.
  const A = {
    price: 339.01, shares: 997, debt: 52483, cash: 1968, tax: 0.24,
    wacc: 0.0857873550668794,
    revenue: 164683, capex: 3679, nwc: 10009, nwcPct: 0.06077737228493,
    growth: [0.045, 0.025, 0.030, 0.035, 0.035, 0.033, 0.031, 0.029, 0.027, 0.025, 0.025],
    margin: [0.125, 0.125, 0.125, 0.125, 0.127, 0.128, 0.129, 0.130, 0.131, 0.132, 0.132],
    daStart: 0.02502383366832, daEnd: 0.02133796445292,
    g: 0.025, ronic: 0.25, elapsed: 0.79178082191781,
  };

  function dcf(dGrowth, dMargin, dWacc) {
    const wacc = A.wacc + dWacc, fcf = [];
    let revenue = A.revenue, capex = A.capex, nwc = A.nwc, pv = 0;
    for (let t = 1; t <= 11; t++) {
      const growth = 1 + A.growth[t - 1] + dGrowth;
      revenue *= growth;
      capex *= growth;
      const nopat = revenue * (A.margin[t - 1] + dMargin) * (1 - A.tax);
      if (t === 11) {
        pv += nopat * (1 - A.g / A.ronic) / (wacc - A.g) / Math.pow(1 + wacc, 10 - A.elapsed);
        break;
      }
      const da = revenue * (A.daStart + (A.daEnd - A.daStart) * (t - 1) / 9);
      const nextNwc = revenue * A.nwcPct;
      const cash = nopat + da - capex - (nextNwc - nwc);
      nwc = nextNwc;
      fcf.push(cash);
      pv += cash * (t === 1 ? 1 - A.elapsed : 1) / Math.pow(1 + wacc, t - A.elapsed);
    }
    return { fcf, value: (pv - A.debt + A.cash) / A.shares };
  }

  const $ = id => document.getElementById(id);
  const knobs = { growth: $('k-growth'), margin: $('k-margin'), wacc: $('k-wacc') };
  const base = dcf(0, 0, 0);
  const avgGrowth = A.growth.slice(0, 10).reduce((a, b) => a + b) / 10;
  const usd = v => '$' + v.toFixed(2);
  const bn = v => billions(v / 1000);
  const shiftText = pts => Math.abs(pts) < 0.05 ? t('Same as my forecast')
    : pts > 0 ? t('{0} points above my forecast', pts.toFixed(1)) : t('{0} points below my forecast', (-pts).toFixed(1));

  // Fixed scales, so bars can be compared while a slider moves.
  const VALUE_MAX = 640, FCF_MAX = 45000;
  const width = v => `calc((100% - 64px) * ${Math.max(0, Math.min(1, v / VALUE_MAX))})`;

  const bars = base.fcf.map((b, i) => {
    const col = document.createElement('div');
    col.className = 'col';
    col.innerHTML = `<i></i><u style="bottom:${b / FCF_MAX * 100}%"></u><span>’${26 + i}</span>`;
    $('t-fcf').append(col);
    return col;
  });
  const tip = document.createElement('div');
  tip.className = 'tooltip';
  $('t-fcf').append(tip);
  let current = base;
  bars.forEach((col, i) => {
    col.addEventListener('pointerenter', () => {
      tip.innerHTML = `<b>${bn(current.fcf[i])}</b>${t('Fiscal {0}', 2026 + i)}<br>${t('My forecast')}: ${bn(base.fcf[i])}`;
      tip.classList.add('on');
      const x = col.offsetLeft + col.offsetWidth / 2 - tip.offsetWidth / 2;
      tip.style.left = Math.max(0, Math.min($('t-fcf').offsetWidth - tip.offsetWidth, x)) + 'px';
      tip.style.top = '-34px';
    });
    col.addEventListener('pointerleave', () => tip.classList.remove('on'));
  });

  function render() {
    const s = {};
    for (const k in knobs) {
      const n = knobs[k];
      s[k] = Number(n.value);
      n.style.setProperty('--fill', (n.value - n.min) / (n.max - n.min) * 100 + '%');
    }
    const r = current = dcf(s.growth / 100, s.margin / 100, s.wacc / 100);

    const shown = {
      growth: (avgGrowth * 100 + s.growth).toFixed(2) + '%',
      margin: (A.margin[9] * 100 + s.margin).toFixed(1) + '%',
      wacc: (A.wacc * 100 + s.wacc).toFixed(2) + '%',
    };
    for (const k in knobs) {
      $('o-' + k).textContent = shown[k];
      $('h-' + k).textContent = shiftText(s[k]);
      knobs[k].setAttribute('aria-valuetext', shown[k] + ', ' + shiftText(s[k]).toLowerCase());
    }

    // Value moves in a straight line with margin, so the margin that matches the price has an exact answer.
    const perPoint = dcf(s.growth / 100, (s.margin + 1) / 100, s.wacc / 100).value - r.value;
    const gap = (A.price - r.value) / perPoint;
    const pct = (r.value / A.price - 1) * 100;
    $('t-value').textContent = usd(r.value);
    $('t-said').textContent = Math.abs(pct) < 0.5
      ? t('That is about what the market pays, $339.01. These are roughly the assumptions behind the price.')
      : pct < 0
        ? t('That is {0}% below the $339.01 market price. To close the gap, margins would have to be another {1} points higher every year.', (-pct).toFixed(1), gap.toFixed(1))
        : t('That is {0}% above the $339.01 market price. Margins could be {1} points lower every year and still support the price.', pct.toFixed(1), (-gap).toFixed(1));
    $('b-value').style.width = width(r.value);
    $('n-value').textContent = usd(r.value);

    bars.forEach((col, i) => { col.firstChild.style.height = Math.max(0, r.fcf[i] / FCF_MAX * 100) + '%'; });
    $('t-rows').innerHTML = r.fcf.map((v, i) => `<tr><td>${2026 + i}</td><td>${bn(v)}</td><td>${bn(base.fcf[i])}</td></tr>`).join('');
  }

  function set(growth, margin, wacc) {
    knobs.growth.value = growth; knobs.margin.value = margin; knobs.wacc.value = wacc;
    render();
  }
  for (const k in knobs) knobs[k].addEventListener('input', render);
  $('p-base').addEventListener('click', () => set(0, 0, 0));
  $('p-price').addEventListener('click', () => set(0, 5.2, 0));
  $('b-price').style.width = width(A.price);
  set(0, 0, 0);
})();
