import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { itemById } from '../data/menu';
import { bestOffer, offersFor, subtotal, type Offer } from './offers';

export type Line = { key: string; itemId: string; choices: string[]; extra: number; qty: number };
export type Order = {
  id: string; code: string; lines: Line[]; total: number; saved: number; offer?: string;
  mode: Mode; table: string; at: number; collected: boolean;
};
export type Mode = 'Takeaway' | 'Dine-in';
type Saved = { name: string; cart: Line[]; orders: Order[]; mode: Mode; table: string; newMember: boolean };

const KEY = 'mulanfullcha-demo-v1';
const fresh = (): Saved => ({
  name: 'Anas', cart: [], mode: 'Takeaway', table: '', newMember: true,
  orders: [{
    id: 'sample', code: 'A017', mode: 'Takeaway', table: '', saved: 0, total: 2570, collected: true, at: Date.now() - 3 * 86400_000,
    lines: [
      { key: 's1', itemId: 'better', choices: ['Iced', 'Less sweet'], extra: 0, qty: 1 },
      { key: 's2', itemId: 'orange', choices: ['Iced', 'Regular sweet'], extra: 0, qty: 1 },
    ],
  }],
});

function load(): Saved {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return fresh();
    const s: Saved = { ...fresh(), ...JSON.parse(raw) };
    const known = (l: Line) => itemById.has(l.itemId);
    return { ...s, cart: s.cart.filter(known), orders: s.orders.map((o) => ({ ...o, lines: o.lines.filter(known) })) };
  } catch {
    return fresh();
  }
}

function useStoreValue() {
  const [s, setS] = useState(load);
  const [now, setNow] = useState(Date.now);
  const [offerId, setOfferId] = useState<string | null>(null);
  const [toast, setToast] = useState('');
  const patch = (p: Partial<Saved>) => setS((x) => ({ ...x, ...p }));

  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* storage may be blocked */ } }, [s]);
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 2000); return () => clearInterval(t); }, []);
  useEffect(() => { if (!toast) return; const t = setTimeout(() => setToast(''), 2200); return () => clearTimeout(t); }, [toast]);

  const minute = Math.floor(now / 60_000);
  const offers = useMemo(() => offersFor(s.cart, minute * 60_000, s.newMember), [s.cart, minute, s.newMember]);
  const chosen = offers.find((o) => o.id === offerId && o.discount > 0);
  const offer: Offer | null = chosen ?? bestOffer(offers);
  const sum = subtotal(s.cart);
  const total = sum - (offer?.discount ?? 0);

  const merge = (cart: Line[], add: Line[]) => {
    const next = cart.map((l) => ({ ...l }));
    for (const l of add) {
      const same = next.find((x) => x.key === l.key);
      if (same) same.qty += l.qty; else next.push({ ...l });
    }
    return next;
  };

  return {
    ...s, now, offers, offer, sum, total, toast, setOfferId,
    count: s.cart.reduce((n, l) => n + l.qty, 0),
    setName: (name: string) => patch({ name }),
    setMode: (mode: Mode) => patch({ mode }),
    setTable: (table: string) => patch({ table }),
    add(itemId: string, choices: string[], extra: number, qty: number) {
      setS((x) => ({ ...x, cart: merge(x.cart, [{ key: [itemId, ...choices].join('|'), itemId, choices, extra, qty }]) }));
      setToast(`${itemById.get(itemId)!.name} added`);
    },
    setQty: (key: string, qty: number) =>
      setS((x) => ({ ...x, cart: x.cart.map((l) => (l.key === key ? { ...l, qty } : l)).filter((l) => l.qty > 0) })),
    reorder(o: Order) {
      const ok = o.lines.filter((l) => !itemById.get(l.itemId)!.soldOut)
        .map((l) => ({ ...l, key: [l.itemId, ...l.choices].join('|') }));
      setS((x) => ({ ...x, cart: merge(x.cart, ok) }));
      setToast(ok.length ? 'Added to your cart' : 'Those items are sold out today');
    },
    placeOrder() {
      const at = Date.now();
      const order: Order = {
        id: String(at), code: `A${String(18 + s.orders.length - 1).padStart(3, '0')}`, lines: s.cart, total,
        saved: offer?.discount ?? 0, offer: offer?.title, mode: s.mode, table: s.table.trim(), at, collected: false,
      };
      patch({ cart: [], orders: [order, ...s.orders], newMember: s.newMember && offer?.id !== 'new' });
      setOfferId(null);
      setNow(at);
    },
    collect: (id: string) => setS((x) => ({ ...x, orders: x.orders.map((o) => (o.id === id ? { ...o, collected: true } : o)) })),
    reset: () => { setS(fresh()); setOfferId(null); setToast('Demo reset'); },
  };
}

const Ctx = createContext<ReturnType<typeof useStoreValue> | null>(null);
export const StoreProvider = ({ children }: { children: ReactNode }) => <Ctx.Provider value={useStoreValue()}>{children}</Ctx.Provider>;
export const useStore = () => useContext(Ctx)!;

/** Demo timing. Replace with the status your kitchen screen sends. */
export const steps = ['Received', 'Preparing', 'Ready'] as const;
export const stepOf = (o: Order, now: number) => (now - o.at < 8_000 ? 0 : now - o.at < 20_000 ? 1 : 2);
