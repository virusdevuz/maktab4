/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./apps/**/templates/**/*.html",
    "./static/js/**/*.js",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: {
          50: "#f5f7f7",
          100: "#e9edec",
          200: "#d5dedc",
          300: "#b3c5c1",
          400: "#8ba7a1",
          500: "#6d8c86",
          600: "#56716c",
          700: "#465b58",
          800: "#3b4b49",
          900: "#1f2b2a",
          950: "#101a19",
        },
        sand: {
          50: "#fdfbf6",
          100: "#faf5e9",
          200: "#f4ead3",
          300: "#ead8ae",
          400: "#ddc081",
          500: "#cba45a",
          600: "#b68a45",
          700: "#966e37",
          800: "#7b5932",
          900: "#654a2c",
        },
        jade: {
          50: "#f0faf6",
          100: "#dcf4ea",
          200: "#bce8d8",
          300: "#8ad5bd",
          400: "#53ba9c",
          500: "#2f9e83",
          600: "#207f6a",
          700: "#1b6657",
          800: "#185147",
          900: "#15433b",
          950: "#0a2823",
        },
      },
      fontFamily: {
        sans: ["Manrope", "Aptos", "Segoe UI", "system-ui", "sans-serif"],
        display: ["Cormorant Garamond", "Iowan Old Style", "Palatino Linotype", "Georgia", "serif"],
        mono: ["Cascadia Code", "Consolas", "monospace"],
      },
      boxShadow: {
        glass: "0 24px 70px -30px rgba(16, 26, 25, 0.35)",
        "glass-sm": "0 12px 35px -20px rgba(16, 26, 25, 0.35)",
        gold: "0 0 0 1px rgba(203, 164, 90, 0.35), 0 20px 50px -28px rgba(203, 164, 90, 0.6)",
      },
      backgroundImage: {
        "grain": "url('../img/grain.svg')",
      },
      animation: {
        "fade-up": "fadeUp .8s cubic-bezier(.22,1,.36,1) both",
        float: "float 9s ease-in-out infinite",
        shimmer: "shimmer 2.6s linear infinite",
      },
      keyframes: {
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(22px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-12px)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
    },
  },
  plugins: [],
};
