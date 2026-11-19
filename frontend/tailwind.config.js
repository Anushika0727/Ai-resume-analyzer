/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,jsx}", "./components/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1c1a3a",
        muted: "#6b6a85",
        canvas: "#f6f6fb",
        line: "#e6e5f2",
        brand: {
          50: "#f5f3ff",
          100: "#ede9fe",
          200: "#ddd6fe",
          400: "#9b82f5",
          500: "#7c5cf0",
          600: "#6a43e6",
          700: "#5833c9",
          900: "#2a1b73",
        },
        match: { bg: "#e7f7ee", fg: "#12744a" },
        miss: { bg: "#fdeaea", fg: "#b42323" },
        extra: { bg: "#e6f0fe", fg: "#1d5bbf" },
      },
      fontFamily: {
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        body: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(42,27,115,.05), 0 8px 24px -12px rgba(42,27,115,.12)",
      },
    },
  },
  plugins: [],
};
