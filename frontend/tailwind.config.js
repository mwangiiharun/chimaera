/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{ts,tsx}",
    "./src/components/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: "#6B46C1",
          accent: "#10B981",
          warn: "#F59E0B",
          danger: "#EF4444",
          pink: "#EC4899"
        }
      }
    }
  },
  plugins: []
};