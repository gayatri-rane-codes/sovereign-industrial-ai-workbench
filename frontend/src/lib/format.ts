export function formatTimestampMonospace(date: Date | string | number | null): string {
  if (!date) return '--:--:--';
  const d = date instanceof Date ? date : new Date(date);
  if (Number.isNaN(d.getTime())) return '--:--:--';
  return d.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
}
