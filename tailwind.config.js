/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./static/**/*.js",
    "./attendance/**/*.py",
    "./core/**/*.py",
    "./admin_panel/**/*.py",
    "./accounts/**/*.py",
  ],
  safelist: [
    'grid-cols-1',
    'grid-cols-2',
    'grid-cols-3',
    'grid-cols-4',
    'opacity-40',
  ],
  theme: {
    extend: {
      colors: {
        zinc: {
          750: '#323238',
          850: '#1f1f23',
        }
      }
    },
  },
  plugins: [],
}
