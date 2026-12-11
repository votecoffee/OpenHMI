export const validRange = (minimum, maximum) => Number.isFinite(minimum) && Number.isFinite(maximum)
  && Number.isFinite(maximum - minimum) && maximum > minimum;
export const percentage = (value, minimum, maximum) => 100 * ((Math.min(maximum, Math.max(minimum, value)) - minimum) / (maximum - minimum));

export function readout(value, decimals, language) {
  const options = { minimumFractionDigits: decimals, maximumFractionDigits: decimals, useGrouping: false };
  try { return new Intl.NumberFormat(language, options).format(value); }
  catch { return value.toFixed(decimals); }
}

export const chartColors = ['#364e64', '#694d35', '#3b6055', '#5b4d70', '#765355', '#435965', '#655b36', '#495947'];
