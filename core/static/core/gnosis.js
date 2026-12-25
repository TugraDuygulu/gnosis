// Small progressive enhancements. Every page works without this file.
(function () {
  "use strict";

  // "/" focuses the search box unless the user is typing somewhere.
  document.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    var target = event.target;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable) return;
    var search = document.querySelector("[data-search]");
    if (search) { event.preventDefault(); search.focus(); }
  });

  // Outcome list filters: buttons carry data-filter, rows carry data-kind. The
  // status line (data-filter-status) tells screen readers, and paper, what is shown.
  var filterGroups = [];
  function applyFilter(group, button) {
    var list = document.getElementById(group.dataset.filters);
    var rows = list.querySelectorAll("[data-kind]"), filter = button.dataset.filter, shown = 0;
    group.querySelectorAll("button").forEach(function (other) {
      other.setAttribute("aria-pressed", String(other === button));
    });
    rows.forEach(function (row) {
      row.hidden = filter !== "all" && row.dataset.kind.split(" ").indexOf(filter) < 0;
      if (!row.hidden) shown++;
    });
    var empty = list.querySelector("[data-filter-empty]");
    if (empty) empty.hidden = shown > 0;
    var status = document.querySelector("[data-filter-status='" + list.id + "']");
    if (status) {
      status.textContent = filter === "all" ? "Showing all " + rows.length + " outcomes."
        : "Showing " + shown + " of " + rows.length + " outcomes: " + button.firstChild.textContent.trim() + ".";
    }
  }
  document.querySelectorAll("[data-filters]").forEach(function (group) {
    if (!document.getElementById(group.dataset.filters)) return;
    group.hidden = false;
    filterGroups.push(group);
    group.querySelectorAll("button").forEach(function (button) {
      button.addEventListener("click", function () { applyFilter(group, button); });
    });
  });

  // Going to an outcome row (a chart bar, a heat-map cell, #outcome-12 in the address):
  // a filter that hides it goes back to "All", then the row opens. Rows are named
  // by key because two codes can share a slug (PO1 and PÖ1 are both "po1"); an
  // older #po1 link still finds its row while only one row has that code.
  function find(id) {
    if (!id) return null;
    var row = document.getElementById(id);
    if (row) return row.tagName === "DETAILS" ? row : null;
    var named = Array.prototype.filter.call(document.querySelectorAll("details[data-code]"), function (each) {
      return each.dataset.code === id;
    });
    return named.length === 1 ? named[0] : null;
  }
  function reveal(id) {
    var row = find(id);
    if (!row) return null;
    if (row.hidden) {
      filterGroups.forEach(function (group) {
        if (document.getElementById(group.dataset.filters).contains(row)) {
          applyFilter(group, group.querySelector("[data-filter='all']"));
        }
      });
    }
    row.open = true;
    return row;
  }
  document.querySelectorAll(".bars a[href^='#']").forEach(function (bar) {
    bar.addEventListener("click", function (event) {
      var id = bar.getAttribute("href").slice(1), row = reveal(id);
      if (!row) return;
      event.preventDefault();
      if (location.hash !== "#" + id) history.pushState(null, "", "#" + id);
      row.scrollIntoView({ block: "start" });
      row.querySelector("summary").focus({ preventScroll: true });
    });
  });
  function revealFromAddress() {
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (error) { return; }  // a malformed #%E0
    var row = reveal(id);
    if (row && row.id !== id) {  // found by code: the browser had no element to scroll to
      history.replaceState(null, "", "#" + row.id);
      row.scrollIntoView({ block: "start" });
    }
  }
  revealFromAddress();
  window.addEventListener("hashchange", revealFromAddress);
  window.addEventListener("popstate", revealFromAddress);

  // Print: the button needs this file, and every visible outcome row with a
  // calculation prints open (a "Not measured" row says all it has on one line).
  document.querySelectorAll("[data-print]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () { window.print(); });
  });
  var openedForPrint = [];
  window.addEventListener("beforeprint", function () {
    openedForPrint = Array.prototype.filter.call(document.querySelectorAll("details.outcome:not([open]):not(.quiet)"), function (row) {
      row.open = true;
      return true;
    });
  });
  window.addEventListener("afterprint", function () {
    openedForPrint.forEach(function (row) { row.open = false; });
    openedForPrint = [];
  });

  // Buttons with data-busy say the request is on its way, and a second submit is ignored.
  document.querySelectorAll("form [data-busy]").forEach(function (button) {
    var owner = button.form, label = button.textContent;
    owner.addEventListener("submit", function (event) {
      if (owner.dataset.sent) { event.preventDefault(); return; }
      owner.dataset.sent = "1";
      button.textContent = button.dataset.busy;
      button.setAttribute("aria-disabled", "true");
    });
    // A page restored by Back can be submitted again.
    window.addEventListener("pageshow", function () {
      delete owner.dataset.sent;
      button.textContent = label;
      button.removeAttribute("aria-disabled");
    });
  });

  // Grade editor: live percentage, inline checks and unsaved-change count.
  var form = document.querySelector("[data-grade-form]");
  if (!form) return;
  var FILL = [[0, [166, 61, 61]], [40, [194, 101, 42]], [60, [192, 138, 43]], [75, [125, 139, 53]], [85, [62, 123, 85]], [100, [45, 106, 79]]];
  var TEXT = [[0, [142, 47, 47]], [40, [159, 76, 23]], [60, [143, 101, 20]], [75, [91, 103, 36]], [85, [46, 99, 67]], [100, [36, 86, 63]]];
  function mix(stops, value) {
    for (var i = 1; i < stops.length; i++) {
      if (value <= stops[i][0]) {
        var a = stops[i - 1], b = stops[i], t = (value - a[0]) / (b[0] - a[0]);
        return "rgb(" + a[1].map(function (x, k) { return Math.round(x + t * (b[1][k] - x)); }).join(",") + ")";
      }
    }
    return "rgb(" + stops[stops.length - 1][1].join(",") + ")";
  }
  function format(value) { return (Math.round(value * 100) / 100).toFixed(2).replace(/\.00$/, ""); }

  var inputs = form.querySelectorAll("input[data-max]");
  var pending = form.querySelector("[data-pending]");
  var dirty = false;
  inputs.forEach(function (input) {
    if (!("initial" in input.dataset)) input.dataset.initial = input.value.trim();
  });

  function update(input) {
    var live = document.getElementById(input.id + "_live");
    var raw = input.value.trim().replace(",", ".");
    // Match GradeScoreField. An exponent shifts the decimal point before
    // the server checks precision (e.g. 1e-2 has two decimal places).
    var parts = /^[+-]?(?=\d|\.)\d*(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(raw);
    var max = parseFloat(input.dataset.max);
    var bad = false;
    if (live) { live.className = "live"; live.removeAttribute("style"); }
    if (input.value === "") {
      if (live) { live.className = "live empty"; live.textContent = "Not graded yet"; }
    } else if (!parts || Number(raw) < 0 || (parts[1] || "").length - Number(parts[2] || 0) > 2) {
      bad = "Use a number like 42.5";
    } else if (parseFloat(raw) > max) {
      bad = "Maximum is " + input.dataset.max;
    } else if (live) {
      var percent = parseFloat(raw) / max * 100;
      live.style.setProperty("--c", mix(FILL, percent));
      live.style.setProperty("--t", mix(TEXT, percent));
      live.innerHTML = '<i class="sf" aria-hidden="true"></i><span class="sc"></span>';
      live.querySelector(".sc").textContent = format(percent) + "%";
    }
    if (bad && live) { live.className = "live err"; live.textContent = bad; }
    if (bad) input.setAttribute("aria-invalid", "true"); else if (!input.dataset.serverError) input.removeAttribute("aria-invalid");
    input.classList.toggle("changed", input.value !== input.dataset.initial);
    return { changed: input.value !== input.dataset.initial, bad: !!bad };
  }
  function refresh() {
    var changed = 0, bad = 0;
    inputs.forEach(function (input) {
      var state = update(input);
      if (state.changed) changed++;
      if (state.bad) bad++;
    });
    dirty = changed > 0;
    if (pending) {
      pending.textContent = bad ? bad + (bad === 1 ? " score needs fixing" : " scores need fixing")
        : changed ? changed + (changed === 1 ? " unsaved change" : " unsaved changes") : "No changes yet";
      pending.className = "pending" + (changed && !bad ? " has" : "");
    }
  }
  inputs.forEach(function (input) {
    if (input.getAttribute("aria-invalid") === "true") input.dataset.serverError = "1";
    input.addEventListener("input", function () { delete input.dataset.serverError; refresh(); });
  });
  refresh();

  // Grade book: Enter or the arrow keys move down/up the same assessment column.
  if (form.hasAttribute("data-grid")) {
    form.addEventListener("keydown", function (event) {
      var input = event.target;
      if (!input.matches || !input.matches("input[data-max]")) return;
      var step = event.key === "Enter" || event.key === "ArrowDown" ? 1 : event.key === "ArrowUp" ? -1 : 0;
      if (!step) return;
      event.preventDefault();
      var cell = input.closest("td"), row = cell.parentElement;
      var column = Array.prototype.indexOf.call(row.children, cell);
      var next = step > 0 ? row.nextElementSibling : row.previousElementSibling;
      var target = next && next.children[column] && next.children[column].querySelector("input[data-max]");
      if (target) { target.focus(); target.select(); }
    });
  }

  // "Enter grade" links point at one assessment (#id_score_N): start typing there.
  var target = location.hash && document.getElementById(location.hash.slice(1));
  if (target && target.matches("input[data-max]")) { target.focus(); target.select(); }
  form.addEventListener("submit", function () { dirty = false; });
  // A link that says it discards unsaved entries ("Reload grades") leaves without asking again.
  document.querySelectorAll("[data-discard]").forEach(function (link) {
    link.addEventListener("click", function () { dirty = false; });
  });
  window.addEventListener("beforeunload", function (event) {
    if (dirty) { event.preventDefault(); event.returnValue = ""; }
  });
})();
