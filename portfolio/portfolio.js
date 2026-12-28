// Portfolio page. All figures come from data.json, written by tools/update_portfolio.py.
(async () => {
  const $ = (id) => document.getElementById(id);
  const usd = (v) => v.toLocaleString("en-US", { style: "currency", currency: "USD" });
  const signed = (text, v) => (v > 0 ? "+" : v < 0 ? "−" : "") + text;
  const signedUsd = (v) => { v = Math.round(v * 100) / 100; return signed(usd(Math.abs(v)), v); };
  const signedPct = (v) => { v = Math.round(v * 1e4) / 1e4; return signed((Math.abs(v) * 100).toFixed(2) + "%", v); };
  const tone = (v) => (v > 0 ? "gain" : v < 0 ? "loss" : "");
  // Dates are plain calendar days, so they are read and printed in UTC everywhere.
  const time = (iso) => Date.parse(iso + "T00:00:00Z");
  const day = (iso, options = { month: "short", day: "numeric", year: "numeric" }) =>
    new Date(time(iso)).toLocaleDateString(LOCALE, { ...options, timeZone: "UTC" });

  let data;
  try {
    const response = await fetch("data.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(response.status);
    data = await response.json();
  } catch {
    $("as-of").textContent = t("The figures could not be loaded. Please reload the page.");
    return;
  }

  $("as-of").textContent = t("Last updated {0}.", new Date(data.as_of).toLocaleString(LOCALE, {
    timeZone: "America/New_York", month: "long", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit",
    timeZoneName: LANG === "en" ? "short" : undefined, // the translations name the time zone themselves
  }));

  // ---------- Tables ----------
  function cell(row, label, content, className) {
    const td = row.insertCell();
    if (label) td.dataset.label = label;
    if (className) td.className = className;
    td.append(content);
    return td;
  }
  function nameCell(row, symbol, name) {
    const box = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = t(name);
    const hint = document.createElement("span");
    hint.className = "hint";
    hint.textContent = symbol;
    box.append(strong, hint);
    cell(row, "", box);
  }
  const profitText = (item) => `${signedUsd(item.profit)} (${signedPct(item.profit_pct)})`;
  const weight = (v) => (v * 100).toFixed(1) + "%";

  for (const h of data.holdings) {
    const row = $("holding-rows").insertRow();
    nameCell(row, h.symbol, h.name);
    cell(row, t("Share of account"), weight(h.weight));
    cell(row, t("Value"), usd(h.value));
    cell(row, t("Price"), usd(h.price));
    cell(row, t("Average cost"), usd(h.average_cost));
    cell(row, t("Profit or loss"), profitText(h), tone(h.profit));
  }
  const cash = $("holding-rows").insertRow();
  nameCell(cash, "USD", t("Cash"));
  cell(cash, t("Share of account"), weight(data.cash.weight));
  cell(cash, t("Value"), usd(data.cash.value));
  for (let i = 0; i < 3; i++) cell(cash, "", "");

  for (const trade of data.trades) {
    const row = $("trade-rows").insertRow();
    nameCell(row, trade.symbol, trade.name);
    cell(row, t("Date"), day(trade.date));
    cell(row, t("Trade"), trade.side === "SELL" ? t("Sold") : t("Bought"));
    cell(row, t("Price"), usd(trade.price));
    cell(row, t("Amount"), usd(trade.amount));
    if (trade.side === "SELL") cell(row, t("Profit or loss"), profitText(trade), tone(trade.profit));
    else cell(row, "", "");
  }
  if (!data.trades.length) {
    const td = cell($("trade-rows").insertRow(), "", t("No trades in the past 30 days."));
    td.colSpan = 6;
  }

  // ---------- Periods ----------
  const history = data.history.map(([date, growth, profit]) => ({ date, growth, profit }));
  const last = history[history.length - 1].date;
  const isoDay = (d) => d.toISOString().slice(0, 10);
  function monthsBefore(iso, months) {
    const d = new Date(time(iso)), dayOfMonth = d.getUTCDate();
    d.setUTCDate(1);
    d.setUTCMonth(d.getUTCMonth() - months);
    const monthEnd = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
    d.setUTCDate(Math.min(dayOfMonth, monthEnd));
    return isoDay(d);
  }
  const PERIODS = {
    "1m": monthsBefore(last, 1),
    "60d": isoDay(new Date(time(last) - 60 * 864e5)),
    "ytd": `${last.slice(0, 4) - 1}-12-31`,
    "1y": monthsBefore(last, 12),
  };
  // Changes are measured from the last close on or before the period's first day.
  function pointsFor(period) {
    let first = 0;
    history.forEach((p, i) => { if (p.date <= PERIODS[period]) first = i; });
    const base = history[first];
    return history.slice(first).map((p) => ({ date: p.date, usd: p.profit - base.profit, pct: p.growth / base.growth - 1 }));
  }

  // ---------- Chart ----------
  const NS = "http://www.w3.org/2000/svg";
  const host = $("chart");
  const tip = document.createElement("div");
  tip.className = "tooltip";
  let period = "1y", unit = "usd";

  function el(tag, attributes, parent, content) {
    const node = document.createElementNS(NS, tag);
    for (const key in attributes) node.setAttribute(key, attributes[key]);
    if (content !== undefined) node.textContent = content;
    parent.append(node);
    return node;
  }
  function niceStep(span) {
    const raw = span / 4, power = 10 ** Math.floor(Math.log10(raw));
    return [1, 2, 2.5, 5, 10].map((m) => m * power).find((s) => s >= raw);
  }
  function dateTicks(points, narrow) {
    const months = period === "1y" || period === "ytd";
    if (months) {
      const starts = points.filter((p, i) => i && p.date.slice(0, 7) !== points[i - 1].date.slice(0, 7));
      const every = narrow ? 3 : 1;
      return starts.filter((_, i) => i % every === 0).map((p) => [p, day(p.date, { month: "short" })]);
    }
    const count = narrow ? 3 : 5;
    return Array.from({ length: count }, (_, i) => points[Math.round((i + 0.5) * (points.length - 1) / count)])
      .map((p) => [p, day(p.date, { month: "short", day: "numeric" })]);
  }

  function draw() {
    const points = pointsFor(period);
    const end = points[points.length - 1];
    const other = unit === "usd" ? "pct" : "usd";
    const format = { usd: signedUsd, pct: signedPct };

    $("result-main").textContent = format[unit](end[unit]);
    $("result-main").className = "amount " + tone(end[unit]);
    $("result-other").textContent = format[other](end[other]);
    $("result-other").className = "other " + tone(end[other]);
    $("result-range").textContent = t("{0} to {1}", day(points[0].date), day(end.date));

    const W = host.clientWidth, H = host.clientHeight, narrow = W < 520;
    const m = { t: 10, r: 10, b: 26, l: 52 };
    const values = points.map((p) => p[unit]);
    const lo = Math.min(0, ...values), hi = Math.max(0, ...values);
    const step = niceStep(hi - lo || (unit === "usd" ? 1 : 0.01));
    const bottom = Math.floor(lo / step + 1e-9) * step, top = Math.max(Math.ceil(hi / step - 1e-9) * step, bottom + step);
    const t0 = time(points[0].date), t1 = time(end.date);
    const x = (p) => m.l + (time(p.date) - t0) / (t1 - t0 || 1) * (W - m.l - m.r);
    const y = (v) => m.t + (top - v) / (top - bottom) * (H - m.t - m.b);

    const label = t("Profit and loss, {0} to {1}: {2}, {3}. Use the arrow keys to read each day.", day(points[0].date), day(end.date), signedUsd(end.usd), signedPct(end.pct));
    host.replaceChildren();
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", tabindex: 0, "aria-label": label }, host);
    host.append(tip);
    tip.classList.remove("on");

    const lines = Math.round((top - bottom) / step);
    const digits = unit === "usd" ? (step < 1 ? 2 : 0) : (step < 0.01 ? 1 : 0);
    for (let i = 0; i <= lines; i++) {
      const v = bottom + i * step, zero = Math.abs(v) < step / 1000;
      const size = unit === "usd" ? "$" + Math.abs(v).toFixed(digits) : (Math.abs(v) * 100).toFixed(digits) + "%";
      el("line", { class: zero ? "zero" : "gridline", x1: m.l, x2: W - m.r, y1: y(v), y2: y(v) }, svg);
      el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, svg, !zero && v < 0 ? "−" + size : size);
    }
    for (const [p, text] of dateTicks(points, narrow)) {
      if (x(p) < W - m.r - 12) el("text", { x: x(p), y: H - 6, "text-anchor": "middle" }, svg, text);
    }

    const path = points.map((p, i) => `${i ? "L" : "M"}${x(p).toFixed(1)},${y(p[unit]).toFixed(1)}`).join("");
    el("path", { class: "area", d: `${path}L${x(end)},${y(0)}L${x(points[0])},${y(0)}Z` }, svg);
    el("path", { class: "line", d: path }, svg);
    const crosshair = el("line", { class: "crosshair", y1: m.t, y2: H - m.b, visibility: "hidden" }, svg);
    const dot = el("circle", { class: "dot", r: 5, cx: x(end), cy: y(end[unit]) }, svg);

    let current = points.length - 1;
    function show(i) {
      current = Math.max(0, Math.min(points.length - 1, i));
      const p = points[current], px = x(p);
      crosshair.setAttribute("x1", px);
      crosshair.setAttribute("x2", px);
      crosshair.setAttribute("visibility", "visible");
      dot.setAttribute("cx", px);
      dot.setAttribute("cy", y(p[unit]));
      const value = document.createElement("b");
      value.textContent = `${format[unit](p[unit])}  (${format[other](p[other])})`;
      const date = document.createElement("span");
      date.textContent = day(p.date);
      tip.replaceChildren(value, date);
      tip.classList.add("on");
      const left = px + 12 + tip.offsetWidth > W ? px - 12 - tip.offsetWidth : px + 12;
      tip.style.left = Math.max(0, left) + "px";
      tip.style.top = m.t + "px";
    }
    function hide() {
      tip.classList.remove("on");
      crosshair.setAttribute("visibility", "hidden");
      dot.setAttribute("cx", x(end));
      dot.setAttribute("cy", y(end[unit]));
      current = points.length - 1;
    }
    const track = (event) => {
      const px = event.clientX - host.getBoundingClientRect().left;
      let nearest = 0;
      points.forEach((p, i) => { if (Math.abs(x(p) - px) < Math.abs(x(points[nearest]) - px)) nearest = i; });
      show(nearest);
    };
    svg.addEventListener("pointermove", track);
    svg.addEventListener("pointerdown", track);
    svg.addEventListener("pointerleave", hide);
    svg.addEventListener("blur", hide);
    svg.addEventListener("keydown", (event) => {
      const target = { ArrowLeft: current - 1, ArrowRight: current + 1, Home: 0, End: points.length - 1 }[event.key];
      if (target === undefined) return;
      event.preventDefault();
      show(target);
    });

    const rows = document.createDocumentFragment();
    for (const p of [...points].reverse()) {
      const row = document.createElement("tr");
      cell(row, "", day(p.date));
      cell(row, "", signedUsd(p.usd));
      cell(row, "", signedPct(p.pct));
      rows.append(row);
    }
    $("history-rows").replaceChildren(rows);
  }

  function connect(groupId, choose) {
    const group = $(groupId);
    group.addEventListener("click", (event) => {
      const button = event.target.closest("button");
      if (!button) return;
      for (const b of group.children) b.setAttribute("aria-pressed", b === button);
      choose(button.dataset);
      draw();
    });
  }
  connect("periods", (d) => { period = d.period; });
  connect("units", (d) => { unit = d.unit; });

  let width = 0;
  new ResizeObserver(() => {
    if (host.clientWidth === width) return;
    width = host.clientWidth;
    draw();
  }).observe(host);
})();
