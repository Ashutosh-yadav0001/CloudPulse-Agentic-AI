/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          blue: "#0b4ea2",
          darkblue: "#002a66",
          cyan: "#00a3e0",
          accent: "#f37021",
          gray: "#f4f6f9"
        }
      }
    },
  },
  plugins: [],
}
