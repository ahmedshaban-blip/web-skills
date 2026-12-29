// ads_diag.js - the log, the room check, and the report a page can read.
// Copy to src/ads/ads_diag.js beside ads_core.js.
//
// An ad that does not appear leaves no trace on its own, so every step the core
// takes writes a line here with a reason. Read it in the browser as
// window.__adsLog, or through adsCore.diagnose().

const LIMIT = 200;

function buffer() {
  /** @type {any} */
  const host = window;
  host.__adsLog = host.__adsLog || [];
  return host.__adsLog;
}

export function log(placement, event, detail = '') {
  const line = { at: new Date().toISOString(), placement, event, detail: String(detail) };
  buffer().push(line);
  if (buffer().length > LIMIT) buffer().shift();
  return line;
}

export function entries() {
  return buffer().slice();
}

// A slot with no room is the quietest failure there is: the log says loaded and
// the reader sees nothing. AdSense names it "availableWidth=0"; this names it
// before the request goes out. Height is not checked: a slot is empty until the
// ad arrives, and its height comes with the creative.
export function hasSpace(element) {
  if (!element || !attached(element) || hidden(element)) return false;
  if (typeof element.getBoundingClientRect === 'function') {
    const box = element.getBoundingClientRect();
    if (!box || box.width <= 0) return false;
  }
  return true;
}

function hidden(element) {
  const view = element.ownerDocument && element.ownerDocument.defaultView;
  if (!view || typeof view.getComputedStyle !== 'function') return false;
  for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
    const style = view.getComputedStyle(node);
    if (style && (style.display === 'none' || style.visibility === 'hidden')) return true;
  }
  return false;
}

function attached(element) {
  const doc = element.ownerDocument;
  if (!doc || !doc.body || typeof doc.body.contains !== 'function') return true;
  return doc.body.contains(element);
}

export function describe(element) {
  if (!element) return 'no element';
  const box = typeof element.getBoundingClientRect === 'function' ? element.getBoundingClientRect() : null;
  const size = box ? Math.round(box.width) + ' wide by ' + Math.round(box.height) + ' tall' : 'no measured box';
  return attached(element) ? size : size + ', not in the document';
}

export function slotState(slot) {
  if (!slot) return 'missing';
  if (slot.destroyed) return 'destroyed';
  if (slot.pending) return 'queued';
  if (slot.filled) return 'filled';
  if (slot.empty) return 'empty';
  if (slot.requested) return 'requested';
  return 'defined';
}

// One line per slot, then the last thing that happened to it. The route, the
// gate and the tag come first: a slot renders only when all three say yes.
export function report({ route, gate, slots }) {
  const head = [
    'route ' + (route ? route.id : 'none imported'),
    'consent ' + (gate.consent ? 'granted' : 'not resolved'),
    'tag ' + gate.tag.state + (gate.tag.since ? ' since ' + gate.tag.since : ''),
  ];
  const lines = ['ads: ' + head.join(', ')];
  const last = entries().filter((line) => line.placement === 'core').pop();
  if (last) lines.push('  ' + last.event + ' ' + last.detail);
  if (!slots.size) lines.push('  no slots: define() was never called');
  slots.forEach((slot) => {
    const last = entries().filter((line) => line.placement === slot.placement).pop();
    lines.push('  ' + slot.placement + '  ' + slot.format + '  ' + slotState(slot) +
      (last ? '  last: ' + last.event + ' ' + last.detail : ''));
  });
  return lines.join('\n');
}
