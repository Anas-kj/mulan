import { Check } from 'lucide-react';
import { ItemArt, Magnolia } from '../components/Art';
import { itemById } from '../data/menu';
import { rm } from '../lib/offers';
import { stepOf, steps, useStore, type Order } from '../lib/store';

const when = (t: number) => new Date(t).toLocaleString('en-MY', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

const Lines = ({ order }: { order: Order }) => (
  <ul className="space-y-2">
    {order.lines.map((l) => {
      const item = itemById.get(l.itemId)!;
      return (
        <li key={l.key} className="flex items-center gap-3">
          <span className="grid size-13 shrink-0 place-items-center rounded-xl bg-petal"><ItemArt item={item} className="h-11" /></span>
          <span className="flex-1 leading-tight"><b className="font-semibold">{item.name}</b>{l.choices.length > 0 && <span className="block text-sm text-bark">{l.choices.join(', ')}</span>}</span>
          <span className="tabular-nums">×{l.qty}</span>
        </li>
      );
    })}
  </ul>
);

function Active({ order }: { order: Order }) {
  const { now, collect } = useStore();
  const step = stepOf(order, now);
  return (
    <article className="overflow-hidden rounded-3xl bg-white">
      <div className="relative overflow-hidden bg-plum p-5 text-white">
        <Magnolia fill="#5b2235" className="absolute -top-10 -right-12 size-56" />
        <div className="relative">
          <p>{order.mode}{order.mode === 'Dine-in' && order.table && `, table ${order.table}`}</p>
          <p className="text-6xl leading-none font-bold tabular-nums">{order.code}</p>
          <p className="mt-2 text-lg" aria-live="polite">{['We have your order.', 'Your order is being made.', order.mode === 'Dine-in' ? 'Ready. We are bringing it over.' : 'Ready. Show this number at the counter.'][step]}</p>
          <ol className="mt-4 grid grid-cols-3 gap-2">
            {steps.map((n, i) => (
              <li key={n} className={i <= step ? '' : 'text-white/70'}>
                <span className={`mb-1.5 block h-1.5 rounded-full transition-colors ${i <= step ? 'bg-amber' : 'bg-white/25'}`} />
                <span className="flex items-center gap-1">{n}{i < step && <Check size={16} />}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <div className="space-y-4 p-5">
        <Lines order={order} />
        <p className="flex justify-between border-t border-blush pt-3"><span className="text-bark">{order.saved ? `You saved ${rm(order.saved)}` : 'Pay at the counter'}</span><b className="tabular-nums">{rm(order.total)}</b></p>
        {step === 2 && <button onClick={() => collect(order.id)} className="h-12 w-full rounded-full bg-brand font-semibold text-white">I have my order</button>}
      </div>
    </article>
  );
}

export default function Orders({ openCart }: { openCart: () => void }) {
  const { orders, reorder } = useStore();
  const active = orders.filter((o) => !o.collected), past = orders.filter((o) => o.collected);
  return (
    <div className="min-h-dvh space-y-4 bg-petal px-4 pt-6 pb-32">
      <h1 className="px-1 text-3xl font-bold">Your orders</h1>
      {active.map((o) => <Active key={o.id} order={o} />)}
      {past.length > 0 && <h2 className="px-1 pt-3 text-xl font-bold">Earlier</h2>}
      {past.map((o) => (
        <article key={o.id} className="space-y-4 rounded-3xl bg-white p-5">
          <p className="flex justify-between text-bark"><span>{when(o.at)}{o.id === 'sample' && ' (sample)'}</span><span>{o.mode}</span></p>
          <Lines order={o} />
          <div className="flex items-center justify-between">
            <b className="text-lg tabular-nums">{rm(o.total)}</b>
            <button onClick={() => { reorder(o); openCart(); }} className="h-11 rounded-full bg-blush px-5 font-semibold text-brand-deep">Order again</button>
          </div>
        </article>
      ))}
    </div>
  );
}
