export const defaultTheme = { version: 1, density: 'standard', surface: 'standard', text_scale: 1, station_name: 'OpenHMI' };

export function projectTheme(theme) {
  if (!theme || theme.version !== 1) return { ...defaultTheme };
  return { ...defaultTheme,
    density: ['standard', 'dense', 'touch'].includes(theme.density) ? theme.density : 'standard',
    surface: ['standard', 'light'].includes(theme.surface) ? theme.surface : 'standard',
    text_scale: Number.isFinite(theme.text_scale) && theme.text_scale >= .9 && theme.text_scale <= 1.5 ? theme.text_scale : 1,
    station_name: typeof theme.station_name === 'string' && [...theme.station_name].length >= 1 && [...theme.station_name].length <= 60 ? theme.station_name : 'OpenHMI',
  };
}
