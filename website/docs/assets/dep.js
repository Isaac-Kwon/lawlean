// Article dependency strips on the analysis page: hover or tap a square to see what the article relies on.
(function () {
  var T = {
    en: { ext: "cites", implicit: "term defined elsewhere (candidate)", deleg: "delegates", mutatis: "applies mutatis mutandis",
          vanished: "reference that no longer resolves", none: "No outside dependency found by the rules.",
          cited: function (n, m, top) { return "Cited by " + n + " provision(s) in " + m + " other law(s)" + (top.length ? ": " + top.join(", ") : ""); },
          more: function (k) { return "… and " + k + " more"; } },
    ko: { ext: "인용", implicit: "다른 법령의 정의어 (후보)", deleg: "위임", mutatis: "준용",
          vanished: "찾을 수 없는 참조", none: "규칙으로 찾은 외부 의존이 없습니다.",
          cited: function (n, m, top) { return "다른 법령 " + m + "건에서 " + n + "번 인용됨" + (top.length ? ": " + top.join(", ") : ""); },
          more: function (k) { return "… 외 " + k + "건"; } }
  };
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function render(box, row, lang) {
    var t = T[lang] || T.en, h = '<div class="h">' + esc(row.n) + " " + esc(row.t) + "</div>";
    if (!row.i.length) h += '<div class="hint">' + t.none + "</div>";
    else {
      h += "<ul>";
      row.i.forEach(function (it) {
        var kind = it[0], cls = kind === "mutatis" ? "deleg" : kind, to = it[2] || "";
        if (kind === "vanished" && to.indexOf("|") > 0) to = lang === "ko" ? to.split("|")[0] : to.split(": ")[0] + ": " + to.split("|")[1];
        h += '<li><i class="d-' + cls + '"></i><span><b>' + esc(t[kind]) + "</b> " + esc(it[1]) + (to ? ' <span class="to">→ ' + esc(to) + "</span>" : "") + "</span></li>";
      });
      h += "</ul>";
      if (row.more) h += '<div class="hint">' + t.more(row.more) + "</div>";
    }
    if (row.in && row.in[0]) h += '<div class="in">' + esc(t.cited(row.in[0], row.in[1], row.in[2])) + "</div>";
    box.innerHTML = h;
  }
  function init() {
    document.querySelectorAll(".lx-depwrap").forEach(function (w) {
      var data = JSON.parse(w.querySelector("script.lx-dep-data").textContent);
      var lang = w.getAttribute("data-lang") || "en", box = w.querySelector(".lx-dep-detail");
      var cells = w.querySelectorAll(".lx-dep i");
      function pick(i, pin) {
        cells.forEach(function (c) { c.classList.remove("on"); });
        cells[i].classList.add("on"); render(box, data[i], lang);
        if (pin) w.setAttribute("data-pinned", i);
      }
      cells.forEach(function (c, i) {
        c.addEventListener("mouseenter", function () { pick(i, false); });
        c.addEventListener("click", function () { pick(i, true); });
      });
      w.querySelector(".lx-dep").addEventListener("mouseleave", function () {
        var p = w.getAttribute("data-pinned"); if (p !== null) pick(+p, false);
      });
      var first = Array.prototype.findIndex.call(data, function (r) { return r.c === "vanished"; });
      pick(first >= 0 ? first : 0, true);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
