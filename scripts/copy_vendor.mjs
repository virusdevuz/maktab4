import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";

const root = resolve(process.cwd());
const files = [
  ["node_modules/alpinejs/dist/cdn.min.js", "static/vendor/alpine.min.js"],
  ["node_modules/htmx.org/dist/htmx.min.js", "static/vendor/htmx.min.js"],
  ["node_modules/gsap/dist/gsap.min.js", "static/vendor/gsap.min.js"],
  ["node_modules/gsap/dist/ScrollTrigger.min.js", "static/vendor/scrolltrigger.min.js"],
  ["node_modules/swiper/swiper-bundle.min.js", "static/vendor/swiper-bundle.min.js"],
  ["node_modules/swiper/swiper-bundle.min.css", "static/vendor/swiper-bundle.min.css"],
  ["node_modules/lucide/dist/umd/lucide.min.js", "static/vendor/lucide.min.js"],
];

for (const [from, to] of files) {
  const destination = resolve(root, to);
  mkdirSync(dirname(destination), { recursive: true });
  copyFileSync(resolve(root, from), destination);
  if (to.endsWith(".js")) {
    const content = readFileSync(destination, "utf8");
    const cleaned = content.replace(/\n?\/\/# sourceMappingURL=.*$/gm, "");
    if (cleaned !== content) writeFileSync(destination, cleaned);
  }
  console.log(`copied ${to}`);
}
