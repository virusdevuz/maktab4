(() => {
  "use strict";

  const rules = {
    length: (value) => value.length >= 10,
    upper: (value) => /[A-Z]/.test(value),
    lower: (value) => /[a-z]/.test(value),
    digit: (value) => /\d/.test(value),
    special: (value) => /[^A-Za-z0-9\s]/.test(value),
  };

  const strengthClasses = ["", "is-weak", "is-medium", "is-strong"];

  document.querySelectorAll("[data-password-meter]").forEach((meter) => {
    const input = meter.querySelector("[data-password-input]");
    const panel = meter.querySelector("[data-password-panel]");
    if (!input || !panel) return;

    const label = meter.querySelector("[data-password-label]");
    const progress = meter.querySelector("[data-password-progress]");
    const bars = Array.from(meter.querySelectorAll("[data-password-bar]"));
    const items = {};

    Object.keys(rules).forEach((name) => {
      items[name] = meter.querySelector(`[data-password-rule="${name}"]`);
    });

    const labels = [
      meter.dataset.emptyLabel || "Parol kiriting",
      meter.dataset.weakLabel || "Past",
      meter.dataset.mediumLabel || "O‘rta",
      meter.dataset.strongLabel || "Kuchli",
    ];

    let hideTimer = null;
    let lastLevel = -1;

    const update = () => {
      const value = input.value || "";
      const checks = {};
      let score = 0;

      Object.entries(rules).forEach(([name, test]) => {
        checks[name] = test(value);
        if (checks[name]) score += 1;
      });

      const level = score >= 5 ? 3 : score >= 3 ? 2 : score > 0 ? 1 : 0;
      const strengthClass = strengthClasses[level];

      Object.entries(items).forEach(([name, item]) => {
        if (item) item.classList.toggle("is-met", checks[name]);
      });

      bars.forEach((bar, index) => {
        bar.classList.remove("is-weak", "is-medium", "is-strong");
        const active =
          (index === 0 && score > 0) ||
          (index === 1 && score >= 3) ||
          (index === 2 && score >= 5);
        if (active && strengthClass) bar.classList.add(strengthClass);
      });

      if (level === lastLevel) return;
      lastLevel = level;

      if (label) {
        label.textContent = labels[level];
        label.classList.remove("is-weak", "is-medium", "is-strong");
        if (strengthClass) label.classList.add(strengthClass);
      }
      if (progress) progress.setAttribute("aria-valuenow", String(level));
    };

    const open = () => {
      if (hideTimer) {
        window.clearTimeout(hideTimer);
        hideTimer = null;
      }
      panel.hidden = false;
      panel.setAttribute("aria-hidden", "false");
      update();
    };

    const close = () => {
      panel.hidden = true;
      panel.setAttribute("aria-hidden", "true");
    };

    // Let a click on the next field finish before collapsing the panel. Hiding
    // immediately on blur can shift the form under the pointer mid-click.
    const scheduleClose = () => {
      if (hideTimer) window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(() => {
        hideTimer = null;
        if (document.activeElement !== input) close();
      }, 160);
    };

    input.addEventListener("focus", open);
    input.addEventListener("input", () => {
      if (panel.hidden) open();
      else update();
    });
    input.addEventListener("blur", scheduleClose);

    update();
    close();
  });
})();
