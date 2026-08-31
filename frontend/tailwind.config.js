/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        slate: {
          950: '#0b0f19',
          900: '#0f172a',
          850: '#131d33',
          800: '#1e293b',
          750: '#26334d',
          700: '#334155'
        },
        cyan: {
          400: '#22d3ee',
          500: '#06b6d4',
          900: '#164e63'
        },
        emerald: {
          400: '#34d399',
          500: '#10b981',
          950: '#022c22'
        },
        rose: {
          400: '#fb7185',
          500: '#f43f5e',
          950: '#4c0519'
        }
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif']
      }
    },
  },
  plugins: [],
}
