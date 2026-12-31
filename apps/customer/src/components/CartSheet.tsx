import { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { hours, itemById } from '../data/menu';
import { lineTotal, malaysia, rm } from '../lib/offers';
import { useStore } from '../lib/store';
import { ItemArt } from './Art';
import ModeToggle from './ModeToggle';
import Sheet from './Sheet';
import Stepper from './Stepper';

export default function CartSheet({ onClose, onPlaced }: { onClose: () => void; onPlaced: () => void }) {
  const s = useStore();
  const [showOffers, setShowOffers] = useState(false);
  const [error, setError] = useState('');
  const { minutes } = malaysia(s.now);
  const closed = minutes < hours.from || minutes >= hours.to;

  const place = () => {
    if (s.mode === 'Dine-in' && !s.table.trim()) return setError('Enter your table number so we can bring your order.');
    s.placeOrder();
    onPlaced();
  };

  return (
    <Sheet label="Your cart" onClose={onClose}>
      <h2 className="px-5 pt-5 pb-3 text-2xl font-bold">Your cart</h2>
      {s.cart.length === 0 ? (
        <div className="px-5 pb-10">
          <p className="text-bark">Nothing here yet. Pick a drink or a dish from the menu.</p>
          <button onClick={onClose} className="mt-5 h-12 rounded-full bg-brand px-6 font-semibold text-white">Back to the menu</button>
        </div>
      ) : (
        <>
          <div className="space-y-5 overflow-y-auto px-5 pb-5">
            <ul className="divide-y divide-blush">
              {s.cart.map((l) => {
                const item = itemById.get(l.itemId)!;
                return (
                  <li key={l.key} className="flex items-center gap-3 py-3">
                    <div className="grid size-16 shrink-0 place-items-center rounded-2xl bg-petal"><ItemArt item={item} className="h-13" /></div>
                    <div className="min-w-0 flex-1">
                      <p className="leading-tight font-semibold">{item.name}</p>
                      <p className="text-sm text-bark">{l.choices.join(', ')}</p>
                      <p className="tabular-nums">{rm(lineTotal(l))}</p>
                    </div>
                    <Stepper qty={l.qty} onChange={(n) => s.setQty(l.key, n)} label={item.name} />
                  </li>
                );
              })}
            </ul>

            <div className="rounded-2xl bg-petal p-4">
              <button onClick={() => setShowOffers(!showOffers)} aria-expanded={showOffers} className="flex w-full items-center gap-3 text-left">
                <span className="flex-1">
                  <span className="block font-semibold">{s.offer ? `${s.offer.value}: ${s.offer.title}` : 'No offer applied yet'}</span>
                  <span className="text-sm text-bark">{s.offer ? 'Applied for you. One offer per bill.' : 'See what you can unlock'}</span>
                </span>
                <ChevronDown className={showOffers ? 'rotate-180' : ''} />
              </button>
              {showOffers && (
                <ul className="mt-3 space-y-1">
                  {s.offers.map((o) => (
                    <li key={o.id}>
                      <button disabled={!o.discount} onClick={() => s.setOfferId(o.id)} aria-pressed={o.id === s.offer?.id}
                        className="flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-left aria-pressed:bg-white disabled:text-bark">
                        <span><span className="block">{o.title}</span>{o.hint && <span className="text-sm">{o.hint}</span>}</span>
                        <span className="shrink-0 font-semibold tabular-nums">{o.discount ? `−${rm(o.discount)}` : o.value}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <ModeToggle />
              {s.mode === 'Dine-in' && (
                <label className="mt-3 block">
                  <span className="font-semibold">Table number</span>
                  <input id="table" inputMode="numeric" maxLength={4} value={s.table} onChange={(e) => { s.setTable(e.target.value); setError(''); }}
                    className="mt-1 h-12 w-full rounded-xl border border-bark/40 px-4 text-base" />
                </label>
              )}
              {error && <p role="alert" className="mt-2 font-medium text-brand">{error}</p>}
              {closed && <p className="mt-3 text-bark">The shop is closed now. We'll prepare your order when it opens at 11:30.</p>}
            </div>
          </div>
          <div className="border-t border-blush p-4">
            <div className="mb-3 flex items-end justify-between px-1">
              <span className="text-bark">Pay at the counter</span>
              <span className="text-right tabular-nums">
                {s.offer && <span className="mr-2 text-bark line-through">{rm(s.sum)}</span>}
                <span className="text-2xl font-bold">{rm(s.total)}</span>
              </span>
            </div>
            <button onClick={place} className="h-13 w-full rounded-full bg-brand text-lg font-semibold text-white active:bg-brand-deep">Place order</button>
          </div>
        </>
      )}
    </Sheet>
  );
}
