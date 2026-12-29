/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: '#15803D',
        'primary-hover': '#166534',
        'on-primary': '#FFFFFF',
        'primary-container': '#F0FDF4',
        'on-primary-container': '#14532D',
        secondary: '#1F2937',
        'on-secondary': '#FFFFFF',
        surface: '#FFFFFF',
        'surface-container-high': '#F3F4F6',
        'on-surface': '#1F2937',
        'on-surface-variant': '#4B5563',
        outline: '#E5E7EB',
        'outline-strong': '#D1D5DB',
        success: '#16A34A',
        'success-container': '#DCFCE7',
        'on-success-container': '#14532D',
        warning: '#EA580C',
        'warning-container': '#FFEDD5',
        'on-warning-container': '#7C2D12',
        error: '#DC2626',
        'error-container': '#FEE2E2',
        'on-error-container': '#7F1D1D',
      },
      fontFamily: {
        display: ['"Red Hat Display"', 'sans-serif'],
        headline: ['"Red Hat Display"', 'sans-serif'],
        body: ['"Instrument Sans"', 'sans-serif'],
        mono: ['"Red Hat Mono"', 'monospace'],
      },
    },
  },
  plugins: [],
};