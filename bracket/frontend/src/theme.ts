import { createTheme } from '@mantine/core';

import './brand.css';

// Paleta: tonalidades de rojo (acción / marca), negro y grises (base), blanco (texto).
const red = [
  '#fff0f0',
  '#ffdcdc',
  '#ffb8b8',
  '#ff8e8e',
  '#fb6262',
  '#ef4044',
  '#d92027',
  '#b8161e',
  '#98121a',
  '#780e15',
] as const;

// Reemplaza la escala `dark` de Mantine por negros cálidos, a tono con el emblema.
const dark = [
  '#efebe4',
  '#cdc7bd',
  '#aaa297',
  '#7d766c',
  '#413b35',
  '#2e2925',
  '#211d1a',
  '#171412',
  '#0f0d0c',
  '#0a0908',
] as const;

// Crema del emblema (`cream.3` es el tono exacto). Para texto usar var(--ui-heading).
const cream = [
  '#fdf8ee',
  '#f8ecd5',
  '#efd8ae',
  '#e4c084',
  '#d9b06c',
  '#c99c56',
  '#a67d3e',
  '#835f2c',
  '#62461f',
  '#432f14',
] as const;

export const theme = createTheme({
  focusRing: 'auto',
  respectReducedMotion: true,
  primaryColor: 'brand',
  primaryShade: { light: 6, dark: 6 },
  colors: {
    brand: red,
    cream,
    dark,
  },
  defaultRadius: 'md',
  fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif",
  headings: {
    fontFamily: "'Barlow Condensed', Inter, 'Segoe UI', system-ui, Arial, sans-serif",
    fontWeight: '800',
  },
  components: {
    Button: { defaultProps: { fw: 600 } },
    Badge: { defaultProps: { fw: 700 } },
  },
});
