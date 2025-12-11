/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cs2: {
          orange: '#FF6B00',
          blue: '#3B82F6',
          dark: '#1A1A1A',
          darker: '#0F0F0F',
        }
      }
    },
  },
  plugins: [],
}