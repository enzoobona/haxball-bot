import { createTheme } from '@mantine/core';

import '@fontsource/anton/400.css';
import '@fontsource/saira/400.css';
import '@fontsource/saira/500.css';
import '@fontsource/saira/600.css';
import '@fontsource/saira/700.css';
import './brand.css';

// Paleta: el rojo manda (marca y acción); los fondos son negros teñidos de rojo.
const red = [
  '#fff0f1',
  '#ffdde0',
  '#ffb9bf',
  '#ff8b95',
  '#fb5765',
  '#ee2b3d',
  '#db1227',
  '#b90d1f',
  '#8f0a18',
  '#640610',
] as const;

// Reemplaza la escala `dark` de Mantine.
const dark = [
  '#f8ecec',
  '#e0c6c8',
  '#d6c0c2',
  '#916b6f',
  '#56272d',
  '#431a20',
  '#2b0f13',
  '#1c090c',
  '#140608',
  '#0d0304',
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
  // Un escalón más que Mantine; junto con la base de 18px de brand.css.
  fontSizes: {
    xs: '0.8125rem',
    sm: '0.9375rem',
    md: '1rem',
    lg: '1.125rem',
    xl: '1.25rem',
  },
  fontFamily: "Saira, 'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif",
  headings: {
    fontFamily: "Anton, Impact, 'Arial Narrow', sans-serif",
    fontWeight: '400',
  },
  components: {
    Button: { defaultProps: { fw: 600 } },
    Badge: { defaultProps: { fw: 700, size: 'lg' } },
    Container: { defaultProps: { px: { base: 'md', sm: 'xl' } } },
  },
});
