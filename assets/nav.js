// Entries in the bar at the top of every page.
// To add one, add a line here: the label, then the page's path from the site's root folder.
// Then raise the ?v= number on nav.js in every page, so browsers don't keep the old list.
const NAV_ENTRIES = [
  ["Home", "index.html"],
  ["Projects", "projects/index.html"],
  ["Portfolio", "portfolio/index.html"],
];

(() => {
  const script = document.currentScript;
  const root = new URL("../", script.src);
  const clean = (url) => url.pathname.replace(/index\.html$/, "");
  const here = clean(location);

  const nav = document.createElement("nav");
  nav.className = "main";
  nav.setAttribute("aria-label", "Main");
  for (const [label, path] of NAV_ENTRIES) {
    const link = document.createElement("a");
    const url = new URL(path, root);
    link.href = url.href;
    link.textContent = label;
    const target = clean(url);
    if (here === target) link.setAttribute("aria-current", "page");
    // A page inside a section also highlights that section's entry.
    else if (target !== clean(root) && target.endsWith("/") && here.startsWith(target)) link.setAttribute("aria-current", "true");
    nav.append(link);
  }
  script.replaceWith(nav);
})();
