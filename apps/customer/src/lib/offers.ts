import type { Line } from './store';
import { itemById } from '../data/menu';

export const rm = (sen: number) => `RM ${(sen / 100).toFixed(2)}`;

/** Date fields in Malaysia time (UTC+8, no daylight saving), whatever the phone is set to. */
export function malaysia(now: number) {
  const d = new Date(now + 8 * 3600_000);
  return { day: d.toISOString().slice(0, 10), minutes: d.getUTCHours() * 60 + d.getUTCMinutes() };
}

export const lineTotal = (l: Line) => (itemById.get(l.itemId)!.price + l.extra) * l.qty;
export const subtotal = (lines: Line[]) => lines.reduce((s, l) => s + lineTotal(l), 0);

export type Offer = { id: string; value: string; title: string; detail: string; active: boolean; discount: number; hint: string };

const windows = [
  ['lunch', 'Lunch', 12 * 60],
  ['tea', 'Tea time', 15 * 60],
  ['dinner', 'Dinner', 18 * 60],
  ['last', 'Last call', 21 * 60],
] as const;
const clock = (m: number) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;

/**
 * One offer per bill. Rules follow the promotions in the shop's current app.
 * The server must run the same check before charging: never trust a total sent by the phone.
 */
export function offersFor(lines: Line[], now: number, newMember: boolean): Offer[] {
  const { day, minutes } = malaysia(now);
  const sum = subtotal(lines);
  const pct = (p: number) => Math.round((sum * p) / 100);
  const hasMain = lines.some((l) => itemById.get(l.itemId)!.cat === 'main');
  const out: Offer[] = [];

  const mainPct = day <= '2026-12-31' ? 40 : day <= '2027-01-31' ? 33 : 0;
  if (mainPct) {
    out.push({
      id: 'main', value: `${mainPct}% off`, title: 'Whole bill with a main dish',
      detail: `Drinks included. Until ${mainPct === 40 ? '31 Dec 2026' : '31 Jan 2027'}.`,
      active: true, discount: hasMain ? pct(mainPct) : 0, hint: hasMain ? '' : 'Add a main dish to use this',
    });
  }
  if (newMember) {
    out.push({
      id: 'new', value: 'RM 5 off', title: 'New member gift', detail: 'Minimum spend RM 10. No expiry.',
      active: true, discount: sum >= 1000 ? 500 : 0, hint: sum >= 1000 ? '' : `Spend ${rm(1000 - sum)} more to use this`,
    });
  }
  for (const [id, name, from] of windows) {
    const active = minutes >= from && minutes < from + 30;
    out.push({
      id, value: '30% off', title: `${name} half hour`, detail: `Every day, ${clock(from)}–${clock(from + 30)}.`,
      active, discount: active ? pct(30) : 0, hint: active ? '' : `Starts at ${clock(from)}`,
    });
  }
  return out;
}

export const bestOffer = (offers: Offer[]) =>
  offers.reduce<Offer | null>((best, o) => (o.discount > (best?.discount ?? 0) ? o : best), null);
