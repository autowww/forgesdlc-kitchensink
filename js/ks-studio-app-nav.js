/**
 * San — ForgeStudioAppNav vanilla factory for non-React Studio consumers.
 * @module ks-studio-app-nav
 */

function el(tag, className, attrs = {}) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  Object.entries(attrs).forEach(([k, v]) => {
    if (v != null) node.setAttribute(k, String(v));
  });
  return node;
}

/**
 * @param {HTMLElement} container
 * @param {{
 *   items?: Array<{ href: string, label: string, title?: string, active?: boolean }>,
 *   ariaLabel?: string,
 * }} options
 */
export function createStudioAppNav(container, options = {}) {
  let destroyed = false;
  const items = options.items || [];

  container.innerHTML = "";
  const nav = el("nav", "forge-studio-app-nav", {
    hash: "San",
    "data-ks-hash": "San",
    "data-ks-type": "react-primitive",
    "data-ks-name": "forge-studio-app-nav",
    "data-testid": "studio-app-nav",
    "aria-label": options.ariaLabel || "Studio navigation",
  });
  const scroller = el("div", "forge-studio-app-nav__scroller");
  const track = el("div", "forge-studio-app-nav__track");
  scroller.appendChild(track);
  nav.appendChild(scroller);
  container.appendChild(nav);

  function paint() {
    if (destroyed) return;
    track.innerHTML = "";
    items.forEach((item) => {
      const link = el("a", "forge-studio-app-nav__link", {
        href: item.href,
        title: item.title || undefined,
      });
      if (item.active) {
        link.classList.add("forge-studio-app-nav__link--active");
        link.setAttribute("aria-current", "page");
      }
      link.textContent = item.label;
      track.appendChild(link);
    });
  }

  paint();

  return {
    setItems(next) {
      items.length = 0;
      items.push(...(next || []));
      paint();
    },
    destroy() {
      destroyed = true;
      container.innerHTML = "";
    },
  };
}
