// Entries in the bar at the top of every page.
// To add one, add a line here: the label, then the page's path from the site's root folder.
// Then add the label's translations at the end of lang.js, and raise the ?v= numbers of both files in
// every page, so browsers don't keep the old list.
const NAV_ENTRIES = [
  ["Home", "index.html"],
  ["Projects", "projects/index.html"],
  ["Skills", "skills/index.html"],
  ["Portfolio", "portfolio/index.html"],
];

(() => {
  const script = document.currentScript;
  const root = new URL("../", script.src);
  const clean = (url) => url.pathname.replace(/index\.html$/, "");
  const here = clean(location);

  const nav = document.createElement("nav");
  nav.className = "main";
  nav.setAttribute("aria-label", t("Main"));
  for (const [label, path] of NAV_ENTRIES) {
    const link = document.createElement("a");
    const url = new URL(path, root);
    link.href = url.href;
    link.textContent = t(label);
    const target = clean(url);
    if (here === target) link.setAttribute("aria-current", "page");
    // A page inside a section also highlights that section's entry.
    else if (target !== clean(root) && target.endsWith("/") && here.startsWith(target)) link.setAttribute("aria-current", "true");
    nav.append(link);
  }

  const languages = document.createElement("nav");
  languages.className = "languages";
  languages.setAttribute("aria-label", t("Language"));
  for (const { code, name, tag } of LANGUAGES) {
    const link = document.createElement("a");
    link.href = pageIn(code);
    link.lang = link.hreflang = tag;
    link.textContent = name;
    if (code === LANG) link.setAttribute("aria-current", "true");
    // Read the address again on click, to stay at the section being read.
    link.addEventListener("click", () => { link.href = pageIn(code); });
    languages.append(link);
  }
  script.replaceWith(nav, languages);
})();
