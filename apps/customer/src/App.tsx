import { useEffect, useState } from 'react';
import { ClipboardList, CupSoda, House, ShoppingBag, UserRound, type LucideIcon } from 'lucide-react';
import CartSheet from './components/CartSheet';
import ItemSheet from './components/ItemSheet';
import type { Item } from './data/menu';
import { rm } from './lib/offers';
import { StoreProvider, useStore } from './lib/store';
import Account from './screens/Account';
import Home from './screens/Home';
import Menu from './screens/Menu';
import Orders from './screens/Orders';

const tabs: { id: Tab; name: string; Icon: LucideIcon }[] = [
  { id: 'home', name: 'Home', Icon: House },
  { id: 'menu', name: 'Menu', Icon: CupSoda },
  { id: 'orders', name: 'Orders', Icon: ClipboardList },
  { id: 'account', name: 'Account', Icon: UserRound },
];
export type Tab = 'home' | 'menu' | 'orders' | 'account';
const fromHash = (): Tab => tabs.find((t) => t.id === location.hash.slice(1))?.id ?? 'home';

function Shell() {
  const { count, total, toast, orders } = useStore();
  const [tab, setTab] = useState<Tab>(fromHash);
  const [item, setItem] = useState<Item | null>(null);
  const [cart, setCart] = useState(false);
  useEffect(() => { const f = () => setTab(fromHash()); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  useEffect(() => { scrollTo(0, 0); }, [tab]);
  const go = (t: Tab) => { setTab(t); location.hash = t; };
  const waiting = orders.some((o) => !o.collected);

  return (
    <div className="relative mx-auto min-h-dvh max-w-[30rem] bg-white">
      <main>
        {tab === 'home' && <Home go={go} open={setItem} />}
        {tab === 'menu' && <Menu open={setItem} />}
        {tab === 'orders' && <Orders openCart={() => setCart(true)} />}
        {tab === 'account' && <Account />}
      </main>

      <div className="fixed inset-x-0 bottom-0 z-10 mx-auto max-w-[30rem]">
        <p role="status" className={`pointer-events-none absolute inset-x-0 -top-28 mx-auto w-fit rounded-full bg-plum px-5 py-2 text-white transition-opacity ${toast ? 'opacity-100' : 'opacity-0'}`}>{toast}</p>
        {count > 0 && (
          <button onClick={() => setCart(true)} className="absolute right-4 bottom-full mb-3 flex h-14 items-center gap-3 rounded-full bg-plum pr-5 pl-4 text-white shadow-lg shadow-plum/30">
            <span className="relative"><ShoppingBag /><span className="absolute -top-2 -right-2.5 grid h-5 min-w-5 place-items-center rounded-full bg-amber px-1 text-sm font-bold text-plum">{count}</span></span>
            <span className="sr-only">items in cart, total</span><b className="tabular-nums">{rm(total)}</b>
          </button>
        )}
        <nav aria-label="Main" className="grid h-20 grid-cols-4 border-t border-blush bg-white px-2">
          {tabs.map(({ id, name, Icon }) => (
            <button key={id} onClick={() => go(id)} aria-current={tab === id ? 'page' : undefined} className="group flex flex-col items-center justify-center gap-0.5 text-sm font-medium text-bark aria-[current=page]:text-brand">
              <span className="relative rounded-full px-4 py-1 group-aria-[current=page]:bg-blush"><Icon size={24} />{id === 'orders' && waiting && <span className="absolute top-0.5 right-2.5 size-2.5 rounded-full bg-brand" />}</span>{name}
            </button>
          ))}
        </nav>
      </div>

      {item && <ItemSheet key={item.id} item={item} onClose={() => setItem(null)} />}
      {cart && <CartSheet onClose={() => setCart(false)} onPlaced={() => { setCart(false); go('orders'); }} />}
    </div>
  );
}

export default function App() {
  return <StoreProvider><Shell /></StoreProvider>;
}
