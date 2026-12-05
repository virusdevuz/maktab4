(() => {
  "use strict";

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        /* Offline support is optional. */
      });
    });
  }

  const root = document.documentElement;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function applyTheme(theme) {
    root.classList.toggle("dark", theme === "dark");
    root.dataset.theme = theme;
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.setAttribute("aria-pressed", String(theme === "dark"));
      button.setAttribute("aria-label", theme === "dark" ? "Yorug' rejimga o'tish" : "Tungi rejimga o'tish");
    });
    document.querySelectorAll("[data-theme-icon]").forEach((icon) => {
      icon.classList.toggle("hidden", theme === "dark");
    });
    document.querySelectorAll("[data-theme-icon-dark]").forEach((icon) => {
      icon.classList.toggle("hidden", theme !== "dark");
    });
    try {
      localStorage.setItem("school4-theme", theme);
    } catch (error) {
      /* Storage can be unavailable in private contexts. */
    }
  }

  function initialTheme() {
    try {
      const stored = localStorage.getItem("school4-theme");
      if (stored === "light" || stored === "dark") return stored;
    } catch (error) {
      /* ignore */
    }
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  applyTheme(initialTheme());

  document.addEventListener("DOMContentLoaded", () => {
    if (window.lucide) {
      window.lucide.createIcons({ attrs: { "stroke-width": 1.7 } });
    }

    const header = document.querySelector("[data-header]");
    const onScroll = () => {
      if (!header) return;
      header.classList.toggle("is-scrolled", window.scrollY > 18);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });

    const progress = document.querySelector("[data-scroll-progress]");
    if (progress) {
      const update = () => {
        const height = document.documentElement.scrollHeight - window.innerHeight;
        const percentage = height > 0 ? (window.scrollY / height) * 100 : 0;
        progress.style.transform = `scaleX(${Math.min(percentage, 100) / 100})`;
      };
      update();
      window.addEventListener("scroll", update, { passive: true });
    }

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        applyTheme(root.classList.contains("dark") ? "light" : "dark");
      });
    });

    const searchDialog = document.querySelector("[data-search-dialog]");
    const searchInput = searchDialog ? searchDialog.querySelector("input[type='search']") : null;
    const openSearch = () => {
      if (!searchDialog) return;
      searchDialog.classList.add("is-open");
      searchDialog.setAttribute("aria-hidden", "false");
      document.body.classList.add("overflow-hidden");
      window.setTimeout(() => searchInput && searchInput.focus(), 50);
    };
    const closeSearch = () => {
      if (!searchDialog) return;
      searchDialog.classList.remove("is-open");
      searchDialog.setAttribute("aria-hidden", "true");
      document.body.classList.remove("overflow-hidden");
      document.querySelectorAll("[data-search-trigger]").forEach((button) => button.focus());
    };
    document.querySelectorAll("[data-search-trigger]").forEach((button) => {
      button.addEventListener("click", openSearch);
    });
    if (searchDialog) {
      searchDialog.querySelectorAll("[data-search-close]").forEach((button) => {
        button.addEventListener("click", closeSearch);
      });
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && searchDialog.classList.contains("is-open")) closeSearch();
        if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
          event.preventDefault();
          openSearch();
        }
      });
    }

    // Gallery lightbox.
    const lightbox = document.querySelector("[data-lightbox]");
    if (lightbox) {
      const image = lightbox.querySelector("[data-lightbox-image]");
      const caption = lightbox.querySelector("[data-lightbox-caption]");
      document.querySelectorAll("[data-lightbox-src]").forEach((trigger) => {
        trigger.addEventListener("click", () => {
          if (!image) return;
          image.src = trigger.getAttribute("data-lightbox-src");
          image.alt = trigger.getAttribute("data-lightbox-alt") || "";
          if (caption) caption.textContent = trigger.getAttribute("data-lightbox-caption") || "";
          lightbox.classList.add("is-open");
          lightbox.setAttribute("aria-hidden", "false");
          document.body.classList.add("overflow-hidden");
        });
      });
      const close = () => {
        lightbox.classList.remove("is-open");
        lightbox.setAttribute("aria-hidden", "true");
        document.body.classList.remove("overflow-hidden");
      };
      lightbox.querySelectorAll("[data-lightbox-close]").forEach((button) => button.addEventListener("click", close));
      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") close();
      });
    }

    // Swiper components are initialised from markup, keeping content optional.
    if (window.Swiper) {
      document.querySelectorAll("[data-swiper]").forEach((element) => {
        const options = {
          slidesPerView: 1.1,
          spaceBetween: 20,
          loop: element.dataset.swiperLoop === "true",
          grabCursor: true,
          pagination: element.dataset.swiperPagination === "false" ? false : { el: element.querySelector(".swiper-pagination"), clickable: true },
          navigation: {
            nextEl: element.querySelector(".swiper-button-next"),
            prevEl: element.querySelector(".swiper-button-prev"),
          },
          breakpoints: {
            640: { slidesPerView: 1.6, spaceBetween: 22 },
            1024: { slidesPerView: Number(element.dataset.swiperSlides || 3), spaceBetween: 26 },
          },
        };
        new window.Swiper(element.querySelector(".swiper"), options);
      });
    }

    // GSAP entrance animations, with a CSS/IO fallback and reduced-motion respect.
    const revealItems = document.querySelectorAll("[data-reveal]");
    if (!reduceMotion && window.gsap && window.ScrollTrigger) {
      window.gsap.registerPlugin(window.ScrollTrigger);
      revealItems.forEach((item) => {
        window.gsap.fromTo(
          item,
          { autoAlpha: 0, y: 30 },
          {
            autoAlpha: 1,
            y: 0,
            duration: 0.9,
            ease: "power3.out",
            scrollTrigger: { trigger: item, start: "top 88%", once: true },
            delay: Number(item.dataset.revealDelay || 0),
          }
        );
      });
    } else if (!reduceMotion && "IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("revealed");
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12 }
      );
      revealItems.forEach((item) => {
        item.style.opacity = "0";
        item.style.transform = "translateY(24px)";
        observer.observe(item);
      });
      document.addEventListener("transitionend", () => {}, true);
    }

    // HTMX swaps can add new Lucide placeholders.
    document.body.addEventListener("htmx:afterSwap", () => {
      if (window.lucide) window.lucide.createIcons({ attrs: { "stroke-width": 1.7 } });
    });

    // Copy-to-clipboard controls.
    document.querySelectorAll("[data-copy]").forEach((button) => {
      button.addEventListener("click", async () => {
        const value = button.getAttribute("data-copy");
        try {
          await navigator.clipboard.writeText(value);
          const original = button.getAttribute("aria-label") || "";
          button.setAttribute("aria-label", "Nusxalandi");
          button.classList.add("text-jade-600", "dark:text-jade-300");
          window.setTimeout(() => {
            button.setAttribute("aria-label", original);
            button.classList.remove("text-jade-600", "dark:text-jade-300");
          }, 1600);
        } catch (error) {
          /* No clipboard permission; leave the control quiet. */
        }
      });
    });
  });
})();
