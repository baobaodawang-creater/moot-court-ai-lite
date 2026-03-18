/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        court: {
          bg: "#0f141d",
          panel: "#171e2a",
          panelSoft: "#1f2937",
          border: "#334155",
          accent: "#b08d57",
          plaintiff: "#ef4444",
          defendant: "#3b82f6",
          judge: "#d4af37"
        }
      },
      boxShadow: {
        panel: "0 10px 30px rgba(0, 0, 0, 0.25)"
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        },
        blink: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0" }
        }
      },
      animation: {
        "fade-up": "fade-up 0.35s ease-out",
        blink: "blink 1s step-end infinite"
      }
    }
  },
  plugins: []
};
