// SPDX-License-Identifier: Apache-2.0
// W10: the theme wraps Markdown tables in a box that scrolls sideways. Make each box reachable by keyboard
// (focusable, with a role and a label) so a table wider than the screen can be scrolled without a pointer.
(function () {
  function run() {
  var ko = (document.documentElement.lang || "").indexOf("ko") === 0;
  var label = ko ? "가로로 스크롤되는 표" : "Scrollable table";
  document.querySelectorAll(".md-typeset__scrollwrap").forEach(function (box) {
    box.setAttribute("tabindex", "0");
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", label);
  });
  }
  if (document.readyState === "complete") run(); else window.addEventListener("load", run);
})();
