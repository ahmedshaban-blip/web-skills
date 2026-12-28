/* The preview's own script. One offline file, no dependencies.

   The page always starts with full motion: it never reads
   prefers-reduced-motion, because the whole point of the preview is to see the
   motion. The Reduced motion switch is a manual, preview-only toggle that shows
   what a reduced-motion visitor gets, using the skill's own 1 ms gate.

   Mode and speed drive the motion through CSS custom properties read by
   longhand transition and animation properties, so a change re-resolves and the
   motion follows the numbers. */
(function () {
  "use strict";

  var spec = JSON.parse(document.getElementById("spec").textContent);
  var root = getComputedStyle(document.documentElement);
  var VP_W = parseFloat(root.getPropertyValue("--vp-w")) || 1120;
  var VP_H = parseFloat(root.getPropertyValue("--vp-h")) || 720;

  /* -- selection text: begin -- */
  function pad2(number) {
    return (number < 10 ? "0" : "") + number;
  }
  function cap(word) {
    return word.charAt(0).toUpperCase() + word.slice(1);
  }
  function selectionText(state) {
    var props = state.proposals, total = props.length, chosen = state.chosen || {};
    var count = 0, i, k;
    for (i = 0; i < props.length; i++) { if (chosen[props[i].id]) { count++; } }
    var page = state.page;
    var out = ["web-motion-design - chosen proposals",
      "Page: " + page.name + (page.job ? " - " + page.job : ""),
      "Default mode: " + page.mode + " | Theme: " + state.theme + " | " +
        count + " of " + total + " chosen", ""];
    var groups = (state.groups && state.groups.length) ? state.groups
      : [{ id: "all", name: "Proposals", proposals: props.map(function (p) { return p.id; }) }];
    for (var g = 0; g < groups.length; g++) {
      var group = groups[g], picked = [];
      for (i = 0; i < props.length; i++) {
        var prop = props[i];
        if (!chosen[prop.id]) { continue; }
        if (group.proposals.indexOf(prop.id) === -1) { continue; }
        picked.push({ prop: prop, index: i + 1 });
      }
      if (!picked.length) { continue; }
      out.push(group.name);
      for (k = 0; k < picked.length; k++) {
        var item = picked[k], p = item.prop;
        var mode = (state.modes && state.modes[p.id]) || p.mode;
        var m = p.modes[mode] || {};
        var timing = m.drawable ? cap(mode) + ", " + (m.duration || 0) + " ms"
          : cap(mode) + ", not timed";
        if (m.drawable && m.angle !== null && m.angle !== undefined) {
          timing += ", " + m.angle + " degrees";
        }
        out.push("- " + pad2(item.index) + " " + p.name + " [" + (p.row || p.id) + "] - " + timing);
      }
      out.push("");
    }
    if (count < total) { out.push("Left out: " + (total - count) + " of " + total); }
    else if (total) { out.push("All " + total + " chosen"); }
    return out.join("\n").replace(/\s+$/, "") + "\n";
  }
  /* -- selection text: end -- */

  var state = {
    chosen: {}, modes: {}, theme: spec.page.theme || "dark", rate: 1, reduce: false
  };
  var byId = {};
  spec.proposals.forEach(function (prop, index) { byId[prop.id] = { prop: prop, index: index }; });

  function num(value, fallback) {
    return (value === undefined || value === null) ? fallback : value;
  }

  function motionOf(card) {
    var entry = byId[card.getAttribute("data-proposal")];
    var mode = state.modes[entry.prop.id] || entry.prop.mode;
    return entry.prop.modes[mode] || {};
  }

  function targetsOf(card) {
    var entry = byId[card.getAttribute("data-proposal")];
    var found = [];
    entry.prop.targets.forEach(function (id) {
      var el = card.querySelector('[data-mid="' + id + '"]');
      if (el) { found.push(el); }
    });
    return found;
  }

  function applyVars(card) {
    var m = motionOf(card), style = card.style;
    var scale = 1 / state.rate;
    var duration = state.reduce ? 1 : num(m.duration, 0);
    var exit = state.reduce ? 1 : num(m.exit, duration);
    style.setProperty("--dur-enter", duration + "ms");
    style.setProperty("--dur-exit", exit + "ms");
    style.setProperty("--stagger", state.reduce ? "0ms" : num(m.stagger, 0) + "ms");
    style.setProperty("--ease-curve", m.easing || "ease-out");
    style.setProperty("--speed", scale);
    var from = m.from || {}, to = m.to || {};
    style.setProperty("--from-opacity", num(from.opacity, 1));
    style.setProperty("--from-x", num(from.x, 0) + "px");
    style.setProperty("--from-y", num(from.y, 0) + "px");
    style.setProperty("--from-scale", num(from.scale, 1));
    style.setProperty("--to-opacity", num(to.opacity, 1));
    style.setProperty("--to-x", num(to.x, 0) + "px");
    style.setProperty("--to-y", num(to.y, 0) + "px");
    style.setProperty("--to-scale", num(to.scale, 1));
    style.setProperty("--from-rotate", num(from.rotateY, 0) + "deg");
    style.setProperty("--to-rotate", num(to.rotateY, 0) + "deg");
    style.setProperty("--dist", num(m.distance, 4) + "px");
    style.setProperty("--pop", num(m.overshoot, 1.08));
  }

  function clearTimers(card) {
    (card._timers || []).forEach(function (id) { clearTimeout(id); });
    card._timers = [];
  }

  function settle(card) {
    var stage = card.querySelector(".stage");
    stage.classList.add("snap");
    targetsOf(card).forEach(function (el) {
      el.classList.remove("from");
      el.classList.add("to");
    });
    void stage.offsetWidth;
    stage.classList.remove("snap");
  }

  function play(card) {
    clearTimers(card);
    var m = motionOf(card);
    var stage = card.querySelector(".stage");
    var targets = targetsOf(card);
    var scale = 1 / state.rate;
    if (!m.drawable || !m.duration) {
      stage.classList.remove("exiting");
      targets.forEach(function (el) { el.classList.remove("from", "to"); });
      return;
    }
    var spread = Math.min(Math.max(0, targets.length - 1),
      Math.max(1, num(m.staggerMax, 1)) - 1) * num(m.stagger, 0);
    var enter = (m.duration + spread) * scale;
    var hold = num(m.hold, 900) * scale;
    var exit = num(m.exit, 0) * scale;

    stage.classList.remove("exiting");
    stage.classList.add("snap");
    targets.forEach(function (el, index) {
      el.classList.remove("to", "from");
      el.style.setProperty("--i", index);
      el.classList.add("from");
    });
    void stage.offsetWidth;
    stage.classList.remove("snap");
    requestAnimationFrame(function () {
      targets.forEach(function (el) {
        el.classList.remove("from");
        el.classList.add("to");
      });
    });

    card._timers.push(setTimeout(function () {
      if (exit) {
        stage.classList.add("exiting");
        targets.forEach(function (el) {
          el.classList.remove("to");
          el.classList.add("from");
        });
        card._timers.push(setTimeout(function () { play(card); }, exit + hold));
      } else {
        card._timers.push(setTimeout(function () { play(card); }, hold));
      }
    }, enter + hold));
  }

  function setCardMode(card, mode) {
    var entry = byId[card.getAttribute("data-proposal")];
    state.modes[entry.prop.id] = mode;
    card.setAttribute("data-mode", mode);
    card.querySelectorAll(".card-modes [data-mode]").forEach(function (button) {
      button.setAttribute("aria-pressed",
        button.getAttribute("data-mode") === mode ? "true" : "false");
    });
    applyVars(card);
    play(card);
  }

  function updateCounts() {
    var total = 0;
    spec.proposals.forEach(function (prop) { if (state.chosen[prop.id]) { total++; } });
    document.querySelectorAll("#chosen-count b, #summary-count b").forEach(function (node) {
      node.textContent = String(total);
    });
    spec.groups.forEach(function (group) {
      var section = document.querySelector('.group[data-group="' + group.id + '"]');
      if (!section) { return; }
      var picked = group.proposals.filter(function (id) { return state.chosen[id]; }).length;
      var count = section.querySelector(".count");
      if (count) { count.textContent = picked + " / " + group.proposals.length + " chosen"; }
      var box = section.querySelector(".group-head input");
      if (box) {
        box.checked = picked === group.proposals.length && picked > 0;
        box.indeterminate = picked > 0 && picked < group.proposals.length;
      }
    });
  }

  function renderSummary() {
    var payload = {
      page: spec.page, groups: spec.groups, proposals: spec.proposals,
      chosen: state.chosen, modes: state.modes, theme: state.theme
    };
    document.getElementById("summary-text").textContent = selectionText(payload);
  }

  function fitAll() {
    document.querySelectorAll(".slot").forEach(function (slot) {
      var stage = slot.parentNode;
      var styles = getComputedStyle(stage);
      var available = stage.clientWidth - parseFloat(styles.paddingLeft) -
        parseFloat(styles.paddingRight);
      var scale = available / VP_W;
      slot.style.setProperty("--s", scale);
      slot.style.width = (VP_W * scale) + "px";
      slot.style.height = (VP_H * scale) + "px";
    });
  }

  function selectSummary() {
    var node = document.getElementById("summary-text");
    var range = document.createRange();
    range.selectNodeContents(node);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    node.focus();
  }

  function copySummary() {
    var text = document.getElementById("summary-text").textContent;
    var note = document.getElementById("copy-note");
    var blocked = function () {
      selectSummary();
      note.textContent = "The browser blocked the clipboard, so the text is selected: press " +
        "Ctrl or Cmd and C to copy it.";
    };
    var copied = function () {
      note.textContent = "Copied. Paste it back with your answers and the build goes from there.";
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(copied, blocked);
      return;
    }
    selectSummary();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (error) { ok = false; }
    if (ok) { copied(); } else { blocked(); }
  }

  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  cards.forEach(function (card) {
    var entry = byId[card.getAttribute("data-proposal")];
    card._timers = [];
    card.querySelector("[data-act='choose']").addEventListener("change", function (event) {
      state.chosen[entry.prop.id] = event.target.checked;
      card.setAttribute("data-chosen", event.target.checked ? "true" : "false");
      updateCounts();
      renderSummary();
    });
    card.querySelectorAll(".card-modes [data-mode]").forEach(function (button) {
      button.addEventListener("click", function () {
        setCardMode(card, button.getAttribute("data-mode"));
        renderSummary();
      });
    });
    card.querySelector("[data-act='replay']").addEventListener("click", function () { play(card); });
    setCardMode(card, entry.prop.mode);
  });

  document.querySelectorAll(".group").forEach(function (section) {
    var box = section.querySelector(".group-head input");
    box.addEventListener("change", function () {
      var on = box.checked;
      section.querySelectorAll(".card").forEach(function (card) {
        var input = card.querySelector("[data-act='choose']");
        input.checked = on;
        input.dispatchEvent(new Event("change"));
      });
    });
  });

  document.querySelectorAll("[data-all-mode]").forEach(function (button) {
    button.addEventListener("click", function () {
      var mode = button.getAttribute("data-all-mode");
      document.querySelectorAll("[data-all-mode]").forEach(function (other) {
        other.setAttribute("aria-pressed",
          other.getAttribute("data-all-mode") === mode ? "true" : "false");
      });
      cards.forEach(function (card) { setCardMode(card, mode); });
      renderSummary();
    });
  });

  document.querySelectorAll("[data-speed]").forEach(function (button) {
    button.addEventListener("click", function () {
      state.rate = parseFloat(button.getAttribute("data-speed"));
      document.querySelectorAll("[data-speed]").forEach(function (other) {
        other.setAttribute("aria-pressed", other === button ? "true" : "false");
      });
      cards.forEach(function (card) { applyVars(card); play(card); });
    });
  });

  document.querySelectorAll("[data-theme-opt]").forEach(function (button) {
    button.addEventListener("click", function () {
      state.theme = button.getAttribute("data-theme-opt");
      document.documentElement.setAttribute("data-theme", state.theme);
      document.querySelectorAll("[data-theme-opt]").forEach(function (other) {
        other.setAttribute("aria-pressed", other === button ? "true" : "false");
      });
      renderSummary();
    });
  });

  document.getElementById("reduce").addEventListener("change", function (event) {
    state.reduce = event.target.checked;
    document.body.classList.toggle("reduce", state.reduce);
    cards.forEach(function (card) { applyVars(card); play(card); });
  });

  document.getElementById("replay-all").addEventListener("click", function () {
    cards.forEach(function (card) { play(card); });
  });
  document.getElementById("copy").addEventListener("click", copySummary);
  document.getElementById("select").addEventListener("click", selectSummary);

  window.addEventListener("resize", fitAll);
  fitAll();
  updateCounts();
  renderSummary();
})();
