// A DOM small enough to run the examples under node, and no smaller: the core
// creates elements, sets ids and attributes, and appends them to the head.

class Element {
  constructor(tagName, ownerDocument) {
    this.tagName = tagName.toUpperCase();
    this.ownerDocument = ownerDocument;
    this.children = [];
    this.parentNode = null;
    this.attributes = {};
    this.style = {};
    this.dataset = {};
    this.className = '';
    this.textContent = '';
    this.src = '';
    this.rel = '';
    this.href = '';
    this.async = false;
    this._id = '';
  }

  get id() {
    return this._id;
  }

  set id(value) {
    this._id = String(value);
    this.attributes.id = String(value);
    this.ownerDocument.index.set(this._id, this);
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
    if (name === 'id') this.id = value;
  }

  getAttribute(name) {
    return name in this.attributes ? this.attributes[name] : null;
  }

  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    if (child.id) this.ownerDocument.index.set(child.id, child);
    return child;
  }

  removeChild(child) {
    const at = this.children.indexOf(child);
    if (at >= 0) this.children.splice(at, 1);
    child.parentNode = null;
    return child;
  }

  remove() {
    if (this.parentNode) this.parentNode.removeChild(this);
  }

  // The box the room check measures. A slot with no width is the one AdSense
  // refuses, so the stub lets a scenario set it.
  getBoundingClientRect() {
    const box = this.box || { width: 300, height: 250 };
    return { width: box.width, height: box.height, top: 0, left: 0, right: box.width, bottom: box.height };
  }

  contains(node) {
    if (node === this) return true;
    return this.children.some((child) => child.contains && child.contains(node));
  }

  replaceChildren(...nodes) {
    this.children.slice().forEach((child) => this.removeChild(child));
    nodes.forEach((node) => this.appendChild(node));
  }
}

class Document {
  constructor() {
    this.index = new Map();
    this.created = [];
    this.head = this.createElement('head');
    this.body = this.createElement('body');
  }

  createElement(tag) {
    const element = new Element(tag, this);
    this.created.push(element);
    return element;
  }

  getElementById(id) {
    return this.index.get(String(id)) || null;
  }
}

// The globals a browser page provides and the examples use, and nothing else.
export function install() {
  const document = new Document();
  const window = {
    document,
    location: { href: 'https://example.test/article' },
    navigator: { userAgent: 'node' },
    CustomEvent: class {
      constructor(type, init) {
        this.type = type;
        this.detail = init ? init.detail : undefined;
      }
    },
    fetch: () => Promise.reject(new Error('no network in the smoke test')),
  };
  window.window = window;
  globalThis.window = window;
  globalThis.document = document;
  globalThis.CustomEvent = window.CustomEvent;
  globalThis.fetch = window.fetch;
  return { window, document };
}

// The script sources the provider appended, in order.
export function scripts(document) {
  return document.head.children.map((child) => child.src || child.href);
}
