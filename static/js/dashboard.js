(function () {
  "use strict";
  var root = document.documentElement;
  function applyTheme(theme) {
    root.classList.toggle("dark", theme === "dark");
    root.dataset.theme = theme;
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.setAttribute("aria-pressed", String(theme === "dark"));
    });
    document.querySelectorAll("[data-theme-icon]").forEach(function (icon) {
      icon.classList.toggle("hidden", theme === "dark");
    });
    document.querySelectorAll("[data-theme-icon-dark]").forEach(function (icon) {
      icon.classList.toggle("hidden", theme !== "dark");
    });
    try { localStorage.setItem("school4-theme", theme); } catch (e) {}
  }
  function initialTheme() {
    try {
      var stored = localStorage.getItem("school4-theme");
      if (stored === "light" || stored === "dark") return stored;
    } catch (e) {}
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  applyTheme(initialTheme());
  document.addEventListener("DOMContentLoaded", function () {
    if (window.lucide) window.lucide.createIcons({ attrs: { "stroke-width": 1.7 } });
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.addEventListener("click", function () {
        applyTheme(root.classList.contains("dark") ? "light" : "dark");
      });
    });
    document.querySelectorAll("[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (!window.confirm(form.getAttribute("data-confirm"))) event.preventDefault();
      });
    });
  });
})();
