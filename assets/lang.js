// The site's three languages.
//
// Pages are written in English. The translations sit in "words" files, one entry per piece of text:
//   "English text": ["Chinese", "Spanish"]
// Words used on many pages are at the end of this file. Each page's own are in the words.js it links.
// When Chinese or Spanish is chosen, the text is swapped as the page loads. Text without an entry stays
// in English, so after changing words on a page run tools/check_translations.py to find what is missing.
//
// ?lang=zh, ?lang=es or ?lang=en at the end of any address opens it in that language, and the choice is remembered.
const LANGUAGES = [
  { code: "en", name: "English", tag: "en" },
  { code: "zh", name: "中文", tag: "zh-CN" },
  { code: "es", name: "Español", tag: "es" },
];

const LANG = (() => {
  const known = (code) => LANGUAGES.some((l) => l.code === code);
  const asked = new URLSearchParams(location.search).get("lang");
  // Storage can be blocked, for example in some private windows.
  try {
    if (known(asked)) localStorage.setItem("lang", asked);
    const saved = localStorage.getItem("lang");
    if (known(saved)) return saved;
  } catch {}
  return known(asked) ? asked : "en";
})();
// Dates use this. Spanish follows US number style (1,234.56), like the figures on the site.
const LOCALE = { en: "en-US", zh: "zh-CN", es: "es-US" }[LANG];

const WORDS = new Map();
function addWords(entries) {
  for (const text in entries) WORDS.set(text, entries[text]);
}

// The text in the chosen language, with {0}, {1}… replaced by the other arguments.
function t(text, ...values) {
  const found = LANG === "en" ? undefined : WORDS.get(text)?.[LANG === "zh" ? 0 : 1];
  return (found || text).replace(/\{(\d)\}/g, (_, i) => values[i]);
}

// An amount given in billions of dollars. The short form is for charts whose note names the unit.
function billions(v, digits = 1, short = false) {
  const sign = v < 0 ? "−" : "", size = Math.abs(v);
  if (LANG === "zh") return sign + (size * 10).toFixed(digits) + (short ? "亿" : "亿美元");
  return sign + "$" + size.toFixed(digits) + (LANG === "en" ? "B" : short ? "" : " mil M");
}

// Address of this page in another language.
function pageIn(code) {
  const url = new URL(location.href);
  url.searchParams.set("lang", code);
  return url.href;
}

(() => {
  if (LANG === "en") return;
  document.documentElement.lang = LANGUAGES.find((l) => l.code === LANG).tag;
  // Show the language in the address bar, so a copied link opens the same way.
  history.replaceState(history.state, "", pageIn(LANG));
  // Keep the English out of sight for the moment before it is swapped.
  document.documentElement.classList.add("translating");

  const ATTRIBUTES = ["alt", "aria-label", "title"];
  const clean = (text) => text.replace(/\s+/g, " ").trim();
  const endsSentence = (text) => /[。，、：；！？）]\s*$/.test(text);

  function translateText(node) {
    const text = clean(node.data);
    if (!WORDS.has(text)) return;
    let before = node.data.match(/^\s*/)[0], after = node.data.match(/\s*$/)[0];
    const translated = t(text);
    // Chinese punctuation already carries its own space.
    if (endsSentence(translated)) after = "";
    if (endsSentence(node.previousSibling?.textContent || "")) before = "";
    node.data = before + translated + after;
  }
  function translate(element) {
    if (element.matches("script, style, [lang]:not(html)")) return;
    for (const name of ATTRIBUTES) {
      const value = element.getAttribute(name);
      if (value) element.setAttribute(name, t(clean(value)));
    }
    for (const node of [...element.childNodes]) {
      if (node.nodeType === Node.TEXT_NODE) translateText(node);
      else if (node.nodeType === Node.ELEMENT_NODE) translate(node);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    try {
      const description = document.querySelector('meta[name="description"]');
      if (description) description.content = t(description.content);
      translate(document.documentElement);
    } finally {
      document.documentElement.classList.remove("translating");
      // The stripe under the top bar shows on pages whose <html> has no class attribute, not even an empty one.
      if (!document.documentElement.classList.length) document.documentElement.removeAttribute("class");
    }
  });
})();

// Words used on more than one page.
addWords({
  "Sihan Liang": ["Sihan Liang", "Sihan Liang"],
  "My estimate": ["我的估值", "Mi estimación"],
  "Market price": ["市场价格", "Precio de mercado"],
  "Anonymous": ["匿名", "Anónimo"],
  "Main": ["主导航", "Principal"],
  "Language": ["语言", "Idioma"],
  "On this page": ["本页内容", "En esta página"],
  "Show as table": ["以表格显示", "Ver como tabla"],
  "© 2026 Sihan Liang ·": ["© 2026 Sihan Liang ·", "© 2026 Sihan Liang ·"],
  "{0} to {1}": ["{0} 至 {1}", "{0} a {1}"],
  "Overview": ["概览", "Resumen"],
  "Extending the NodeBB forum for the classroom": ["为课堂扩展 NodeBB 论坛", "Ampliación del foro NodeBB para el aula"],
  "Node.js": ["Node.js", "Node.js"],
  "JavaScript": ["JavaScript", "JavaScript"],
  "GitHub Actions": ["GitHub Actions", "GitHub Actions"],
  "At a glance": ["一览", "De un vistazo"],
  "Back to all projects": ["返回全部项目", "Volver a todos los proyectos"],
  "Findings": ["主要发现", "Resultados"],
  "Charts": ["图表", "Gráficos"],
  "Verdict": ["结论", "Veredicto"],
  "Files": ["文件", "Archivos"],
  "Delta vs. American Airlines: a three-year financial statement analysis": ["达美航空与美国航空：三年财务报表分析", "Delta y American Airlines: análisis de tres años de estados financieros"],
  "Free cash flow": ["自由现金流", "Flujo de caja libre"],
  "Excel": ["Excel", "Excel"],
  "Read the full report (PDF)": ["阅读完整报告（PDF，英文）", "Leer el informe completo (PDF, en inglés)"],
  "The story in four charts": ["四张图看懂全貌", "La historia en cuatro gráficos"],
  "Price / earnings": ["市盈率（P/E）", "Precio / beneficio (P/E)"],
  "EV / EBITDA": ["EV / EBITDA", "EV / EBITDA"],
  "Valuation across capital structures": ["适用于不同资本结构的估值指标", "Valoración comparable entre distintas estructuras de capital"],
  "Recommendation": ["建议", "Recomendación"],
  "Equity: SELL": ["股票：卖出", "Acciones: VENDER"],
  "How I built it": ["我的制作过程", "Cómo lo hice"],
  "What is Home Depot worth? A discounted cash flow valuation": ["家得宝值多少钱？现金流折现估值", "¿Cuánto vale Home Depot? Una valoración por flujos de caja descontados"],
  "Python": ["Python", "Python"],
  "Actual": ["实际", "Real"],
  "Method": ["方法", "Método"],
  "Predicting household energy use with machine learning": ["用机器学习预测家庭能耗", "Predicción del consumo de energía en los hogares con aprendizaje automático"],
  "scikit-learn": ["scikit-learn", "scikit-learn"],
  "LightGBM": ["LightGBM", "LightGBM"],
  "pandas": ["pandas", "pandas"],
  "Simulated Stock Trading Game": ["模拟股票交易游戏", "Juego de simulación bursátil"],
  "Backtesting": ["回测", "Backtesting"],
  "Regression model": ["回归模型", "Modelo de regresión"],
  "Home": ["首页", "Inicio"],
  "Projects": ["项目", "Proyectos"],
  "Skills": ["技能", "Habilidades"],
  "Portfolio": ["投资组合", "Portafolio"]
});
