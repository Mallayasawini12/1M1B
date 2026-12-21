/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#F0F4FA',
          100: '#DCE5F4',
          200: '#B8CBE8',
          600: '#1E3A6D',
          700: '#172E57',
          800: '#102140',
          900: '#0B1730',
          950: '#070F20',
        },
        royal: {
          50: '#EFF6FF',
          100: '#DBEAFE',
          200: '#BFDBFE',
          500: '#3B82F6',
          600: '#2563EB',
          700: '#1D4ED8',
          800: '#1E40AF',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Plus Jakarta Sans', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(11, 23, 48, 0.04), 0 4px 16px -4px rgba(11, 23, 48, 0.06)',
        cardHover: '0 2px 4px rgba(11, 23, 48, 0.05), 0 12px 28px -8px rgba(11, 23, 48, 0.10)',
        soft: '0 8px 32px -12px rgba(16, 33, 64, 0.14)',
      },
    },
  },
  plugins: [],
}
