/** Controlled layout primitives. Owners supply the current size, bounds and lifecycle. */
function mark(el, hash, name) {
  el.setAttribute('hash', hash);
  Object.assign(el.dataset, { ksHash: hash, ksType: 'component', ksName: name });
  return el;
}

export function createSeparator({ label, controls, vertical, reverse = false, step = 2,
  extent, bounds, read, change, reset }) {
  const el = mark(document.createElement('div'), 'Rsz', 'section-separator');
  el.tabIndex = 0;
  el.setAttribute('role', 'separator');
  el.setAttribute('aria-label', label);
  el.setAttribute('aria-controls', controls);
  el.setAttribute('aria-orientation', vertical ? 'vertical' : 'horizontal');
  el.style.touchAction = 'none';
  el.style.cursor = vertical ? 'col-resize' : 'row-resize';
  const direction = reverse ? -1 : 1;
  function sync() {
    const [min, max] = bounds();
    el.setAttribute('aria-valuemin', String(min));
    el.setAttribute('aria-valuemax', String(max));
    el.setAttribute('aria-valuenow', String(read()));
    el.setAttribute('aria-valuetext', `${Math.round(read())}%`);
  }
  function apply(next) {
    const [min, max] = bounds();
    change(Math.max(min, Math.min(max, next)));
    sync();
  }
  let drag;
  const coordinate = event => vertical ? event.clientX : event.clientY;
  el.addEventListener('pointerdown', event => {
    if (drag || event.button !== 0 || !event.isPrimary || extent() <= 0) return;
    el.setPointerCapture(event.pointerId);
    drag = { id: event.pointerId, start: coordinate(event), size: read(), range: extent() };
    el.focus({ preventScroll: true });
  });
  el.addEventListener('pointermove', event => {
    if (drag?.id === event.pointerId) {
      apply(drag.size + direction * 100 * (coordinate(event) - drag.start) / drag.range);
    }
  });
  function finish(event) {
    if (drag?.id !== event.pointerId) return;
    const previous = drag;
    drag = undefined;
    if (event.type !== 'pointerup') apply(previous.size);
    if (el.hasPointerCapture(previous.id)) el.releasePointerCapture(previous.id);
  }
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(event, finish);
  el.addEventListener('dblclick', () => apply(reset));
  el.addEventListener('keydown', event => {
    const [min, max] = bounds();
    const [back, forward] = vertical ? ['ArrowLeft', 'ArrowRight'] : ['ArrowUp', 'ArrowDown'];
    const values = new Map([['Home', min], ['End', max], ['Enter', reset],
      [back, read() - direction * step], [forward, read() + direction * step]]);
    if (!values.has(event.key)) return;
    event.preventDefault();
    apply(values.get(event.key));
  });
  sync();
  return { element: el, sync };
}

export function createSectionToggle({ name, controls, modes, current, select }) {
  const root = mark(document.createElement('div'), 'Smt', 'section-toggle');
  root.setAttribute('role', 'group');
  root.setAttribute('aria-label', `${name} view`);
  const labels = { expanded: 'Expand', minimized: 'Minimize', collapsed: 'Collapse' };
  for (const mode of modes) {
    if (mode === current) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = current === 'collapsed' && mode === 'expanded' ? 'Restore' : labels[mode];
    button.setAttribute('aria-label', `${button.textContent} ${name}`);
    button.setAttribute('aria-controls', controls);
    button.dataset.mode = mode;
    button.addEventListener('click', () => select(mode));
    root.append(button);
  }
  return root;
}
