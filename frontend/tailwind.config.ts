import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Backgrounds — layered dark, never pure black.
        base: '#0d1117',
        panel: '#161b22',
        'panel-2': '#1a1a2e',
        raised: '#21262d',
        border: {
          DEFAULT: '#30363d',
          muted: '#21262d',
        },
        // Brand accents (from PLAN.md §2).
        accent: '#ecad0a', // yellow
        blue: '#209dd7', // primary
        purple: '#753991', // submit buttons
        // Market direction.
        up: '#3fb950',
        'up-dim': 'rgba(63,185,80,0.14)',
        down: '#f85149',
        'down-dim': 'rgba(248,81,73,0.14)',
        // Text.
        ink: '#e6edf3',
        'ink-dim': '#8b949e',
        'ink-faint': '#6e7681',
      },
      fontFamily: {
        mono: ['var(--font-mono)', 'JetBrains Mono', 'ui-monospace', 'monospace'],
        sans: ['var(--font-sans)', 'Inter', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        '2xs': ['0.6875rem', { lineHeight: '0.875rem' }],
      },
      keyframes: {
        'flash-up': {
          '0%': { backgroundColor: 'rgba(63,185,80,0.35)' },
          '100%': { backgroundColor: 'transparent' },
        },
        'flash-down': {
          '0%': { backgroundColor: 'rgba(248,81,73,0.35)' },
          '100%': { backgroundColor: 'transparent' },
        },
        'pulse-dot': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.35' },
        },
      },
      animation: {
        'flash-up': 'flash-up 500ms ease-out',
        'flash-down': 'flash-down 500ms ease-out',
        'pulse-dot': 'pulse-dot 1.4s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};

export default config;
