import { useEffect, useRef, useState } from 'react';
import { Coffee, CookingPot, CupSoda, Flower2, Leaf, Milk, Plus, Search, Soup, Utensils, Wheat, Citrus, type LucideIcon } from 'lucide-react';
import { ItemArt } from '../components/Art';
import ModeToggle from '../components/ModeToggle';
import { categories, items, type CategoryId, type Item } from '../data/menu';
import { rm } from '../lib/offers';
import { useStore } from '../lib/store';

const icons: Record<CategoryId, LucideIcon> = { wellness: Flower2, milk: Milk, fruit: Citrus, herbal: Leaf, coffee: Coffee, noodles: Soup, main: CookingPot, sticky: Utensils, rice: Wheat };

function Row({ item, open }: { item: Item; open: (i: Item) => void }) {
  return (
    <li>
      <button disabled={item.soldOut} onClick={() => open(item)} className="flex w-full items-center gap-3 py-3 text-left disabled:opacity-55">
        <span className="grid size-22 shrink-0 place-items-center rounded-2xl bg-petal"><ItemArt item={item} className="h-18" /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-lg leading-tight font-semibold">{item.name}</span>
          <span className="block text-sm leading-snug text-bark">{item.blurb}</span>
          <span className="mt-1.5 flex h-8 items-center justify-between font-semibold text-brand tabular-nums">
            {rm(item.price)}
            {item.soldOut ? <span className="text-sm text-bark">Sold out</span> : <span className="grid size-8 place-items-center rounded-full bg-brand text-white"><Plus size={18} /></span>}
          </span>
        </span>
      </button>
    </li>
  );
}

export default function Menu({ open }: { open: (i: Item) => void }) {
  const { offers } = useStore();
  const [query, setQuery] = useState('');
  const [active, setActive] = useState<CategoryId>('wellness');
  const list = useRef<HTMLDivElement>(null);
  const rail = useRef<HTMLElement>(null);
  const jumping = useRef(0);
  const q = query.trim().toLowerCase();
  const found = q ? items.filter((i) => `${i.name} ${i.blurb}`.toLowerCase().includes(q)) : null;
  const live = offers.filter((o) => o.active);

  const spy = () => {
    if (Date.now() < jumping.current || found) return;
    const box = list.current!;
    const sections = [...box.querySelectorAll<HTMLElement>('section[data-cat]')];
    const atEnd = box.scrollTop + box.clientHeight >= box.scrollHeight - 4;
    const cur = atEnd ? sections.at(-1) : sections.filter((s) => s.offsetTop <= box.scrollTop + 60).at(-1);
    if (cur) setActive(cur.dataset.cat as CategoryId);
  };
  const jump = (id: CategoryId) => {
    setQuery('');
    setActive(id);
    jumping.current = Date.now() + 700;
    requestAnimationFrame(() => {
      const el = list.current!.querySelector<HTMLElement>(`[data-cat=${id}]`)!;
      list.current!.scrollTo({ top: el.offsetTop, behavior: 'smooth' });
    });
  };
  useEffect(() => {
    const r = rail.current, b = r?.querySelector<HTMLElement>('[aria-current=true]');
    if (r && b) r.scrollTo({ top: b.offsetTop - r.clientHeight / 2 + b.clientHeight / 2, behavior: 'smooth' });
  }, [active]);

  return (
    <div className="flex h-dvh flex-col pb-20">
      <header className="space-y-3 px-4 pt-5 pb-3">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-2xl leading-tight font-bold">Bell Avenue</h1>
          <div className="w-56"><ModeToggle /></div>
        </div>
        <label className="flex h-12 items-center gap-2 rounded-full bg-petal px-4 focus-within:outline-3 focus-within:outline-amber">
          <Search size={20} className="text-bark" /><span className="sr-only">Search the menu</span>
          <input id="search" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search tea, noodles, mango…" className="w-full bg-transparent text-base outline-none placeholder:text-bark" />
        </label>
        <ul className="no-bar -mx-4 flex gap-2 overflow-x-auto px-4">
          {live.map((o) => (
            <li key={o.id} className="shrink-0 rounded-xl bg-amber px-3 py-1.5"><b>{o.value}</b> {o.title.toLowerCase()}</li>
          ))}
        </ul>
      </header>
      <div className="flex min-h-0 flex-1">
        <nav ref={rail} aria-label="Menu categories" className="no-bar relative w-22 shrink-0 overflow-y-auto rounded-tr-3xl bg-petal pb-10">
          {categories.map((c) => {
            const Icon = icons[c.id] ?? CupSoda;
            return (
              <button key={c.id} aria-current={!found && c.id === active} onClick={() => jump(c.id)}
                className="flex min-h-20 w-full flex-col items-center justify-center gap-1 px-1 text-center text-sm leading-tight text-bark aria-[current=true]:bg-brand aria-[current=true]:font-semibold aria-[current=true]:text-white">
                <Icon size={24} strokeWidth={1.8} />{c.name}
              </button>
            );
          })}
        </nav>
        <div ref={list} onScroll={spy} className="relative min-w-0 flex-1 overflow-y-auto px-4 pb-24">
          {found ? (
            found.length ? <ul className="divide-y divide-blush">{found.map((i) => <Row key={i.id} item={i} open={open} />)}</ul>
              : <p className="pt-6 text-bark">Nothing matches "{query.trim()}". Try a shorter word, or pick a category.</p>
          ) : categories.map((c) => (
            <section key={c.id} data-cat={c.id} className="pt-3">
              <h2 className="text-xl font-bold">{c.name}</h2>
              <ul className="divide-y divide-blush">{items.filter((i) => i.cat === c.id).map((i) => <Row key={i.id} item={i} open={open} />)}</ul>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
