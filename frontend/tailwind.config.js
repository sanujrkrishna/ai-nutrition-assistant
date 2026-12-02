/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "Segoe UI", "system-ui", "sans-serif"],
        display: ['"Fraunces"', "Georgia", "serif"],
      },
      colors: {
        canvas: "#F2F5F3",
        surface: "#FFFFFF",
        ink: "#10241D",
        muted: "#486056",
        border: "#D5DFD9",
        emeraldAccent: "#146C4B",
        emeraldHover: "#0F533A",
        emeraldSoft: "#E3F2EC",
        sageTint: "#EBF1ED",
      },
      boxShadow: {
        card: "0 1px 2px rgba(16, 36, 29, 0.04), 0 8px 24px -12px rgba(16, 36, 29, 0.10)",
        raised: "0 4px 12px rgba(16, 36, 29, 0.08), 0 18px 36px -16px rgba(16, 36, 29, 0.14)",
      },
    },
  },
  plugins: [],
};
