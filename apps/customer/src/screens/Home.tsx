import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Gift, MapPin } from 'lucide-react';
import { Art, ItemArt, Magnolia, type ArtSpec } from '../components/Art';
import { branches, hours, itemById, items, moods, type Item, type Mood } from '../data/menu';
import { malaysia, rm } from '../lib/offers';
import { useStore } from '../lib/store';
import type { Tab } from '../App';

type Slide = { title: string; text: string; cta: string; to: Tab; bg: string; fg: string; petal: string; art: ArtSpec };
const slide = (id: string) => itemById.get(id)!.art;
const slides: (Slide & { from?: string; until?: string })[] = [
  { title: 'Play tic-tac-toe. Win your drink.', text: 'Three wins in a row and it is free. At the counter until 3 January.', cta: 'See the menu', to: 'menu', bg: 'bg-brand', fg: 'text-white', petal: '#e2445c', art: slide('dreams'), until: '2027-01-03' },
  { title: '40% off when you eat with us', text: 'Order any main dish and the whole bill drops, drinks included. Until 31 December.', cta: 'Pick a main dish', to: 'menu', bg: 'bg-amber', fg: 'text-plum', petal: '#f9cf7f', art: slide('kari'), until: '2026-12-31' },
  { title: '33% off when you eat with us', text: 'Order any main dish and the whole bill drops, drinks included. All January.', cta: 'Pick a main dish', to: 'menu', bg: 'bg-amber', fg: 'text-plum', petal: '#f9cf7f', art: slide('kari'), from: '2027-01-01', until: '2027-01-31' },
  { title: 'RM 5 for you, RM 5 for a friend', text: 'You both get it after their first paid order.', cta: 'Invite a friend', to: 'account', bg: 'bg-plum', fg: 'text-white', petal: '#5b2235', art: slide('oolong-peach') },
];

function Hero({ go, day }: { go: (t: Tab) => void; day: string }) {
  const live = slides.filter((s) => (!s.from || day >= s.from) && (!s.until || day <= s.until));
  const ref = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState(0);
  const show = (i: number) => ref.current?.scrollTo({ left: i * ref.current.clientWidth, behavior: 'smooth' });
  return (
    <section aria-label="What's on" className="relative">
      <div ref={ref} tabIndex={0} onScroll={(e) => setAt(Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth))}
        onKeyDown={(e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); show(Math.min(live.length - 1, Math.max(0, at + d))); } }}
        className="no-bar flex snap-x snap-mandatory overflow-x-auto rounded-b-[2.5rem]">
        {live.map((s) => (
          <article key={s.title} className={`relative h-[25rem] w-full shrink-0 snap-center overflow-hidden ${s.bg} ${s.fg}`}>
            <Magnolia fill={s.petal} className="absolute -right-24 -bottom-20 size-96" />
            <Art {...s.art} className="absolute -right-3 bottom-8 h-60 rotate-6 drop-shadow-xl" />
            <div className="relative flex h-full flex-col items-start px-5 pt-20 pb-12">
              <h1 className="max-w-[17rem] text-[2.1rem] leading-[1.02] font-bold text-balance">{s.title}</h1>
              <p className="mt-3 max-w-[11.5rem] leading-snug">{s.text}</p>
              <button onClick={() => go(s.to)} className="mt-auto flex h-11 items-center gap-2 rounded-full bg-white px-5 font-semibold text-plum">{s.cta}<ArrowRight size={18} /></button>
            </div>
          </article>
        ))}
      </div>
      <div className="absolute inset-x-0 bottom-0 flex justify-center">
        {live.map((s, i) => (
          <button key={s.title} onClick={() => show(i)} aria-label={`Show: ${s.title}`} aria-current={i === at} className="group grid h-9 w-7 place-items-center">
            <span className="h-2 w-2 rounded-full bg-white/50 transition-all group-aria-[current=true]:w-5 group-aria-[current=true]:bg-white" />
          </button>
        ))}
      </div>
    </section>
  );
}

export default function Home({ go, open }: { go: (t: Tab) => void; open: (i: Item) => void }) {
  const s = useStore();
  const [mood, setMood] = useState<Mood>('Refreshing');
  const row = useRef<HTMLUListElement>(null);
  useEffect(() => { row.current?.scrollTo({ left: 0 }); }, [mood]);
  const { day, minutes } = malaysia(s.now);
  const isOpen = minutes >= hours.from && minutes < hours.to;
  const picks = items.filter((i) => i.moods.includes(mood) && !i.soldOut);

  return (
    <div className="pb-28">
      <div className="relative">
        <Hero go={go} day={day} />
        <p className="pointer-events-none absolute top-5 left-5 flex items-center gap-2 rounded-full bg-white py-1.5 pr-4 pl-2 font-semibold text-plum">
          <Magnolia fill="#c8102e" className="size-6" />Mulanfullcha <span lang="zh">木兰赋茶</span>
        </p>
      </div>

      <section className="px-5 pt-6">
        <h2 className="text-2xl font-bold">Hello{s.name.trim() && ` ${s.name.trim()}`}, what will it be?</h2>
        <div className="mt-4 grid grid-cols-[1.6fr_1fr] gap-3">
          <button onClick={() => go('menu')} className="flex min-h-32 flex-col justify-between rounded-3xl bg-brand p-4 text-left text-white active:bg-brand-deep">
            <span className="flex items-center justify-between text-2xl font-bold">Order now<ArrowRight /></span>
            <span className="leading-snug">Bell Avenue<br />{isOpen ? 'Open until 23:30' : 'Opens at 11:30'}</span>
          </button>
          <button onClick={() => go('account')} className="flex min-h-32 flex-col justify-between rounded-3xl bg-blush p-4 text-left">
            <Gift className="text-brand" />
            <span className="leading-snug"><b className="block text-lg leading-tight">Get RM 5</b>Invite a friend</span>
          </button>
        </div>
      </section>

      <section className="pt-9">
        <h2 className="px-5 text-2xl font-bold">I feel like something…</h2>
        <div className="no-bar mt-3 flex gap-2 overflow-x-auto px-5 py-1">
          {moods.map((m) => (
            <button key={m} aria-pressed={m === mood} onClick={() => setMood(m)} className="h-11 shrink-0 rounded-full bg-petal px-5 font-semibold aria-pressed:bg-plum aria-pressed:text-white">{m}</button>
          ))}
        </div>
        <ul ref={row} className="no-bar mt-3 flex snap-x scroll-px-5 gap-3 overflow-x-auto px-5 pb-1">
          {picks.map((i) => (
            <li key={i.id} className="w-40 shrink-0 snap-start">
              <button onClick={() => open(i)} className="flex h-full w-full flex-col text-left">
                <span className="grid h-40 place-items-center rounded-3xl bg-blush"><ItemArt item={i} className="h-32" /></span>
                <span className="mt-2 leading-tight font-semibold">{i.name}</span>
                <span className="mt-auto pt-0.5 text-brand tabular-nums">{rm(i.price)}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="px-5 pt-9">
        <h2 className="text-2xl font-bold">Offers today</h2>
        <p className="mt-1 text-bark">Your cart picks the best one for you.</p>
        <ul className="mt-3 divide-y divide-blush">
          {s.offers.map((o) => (
            <li key={o.id} className="flex items-center gap-4 py-3">
              <span className={`w-24 shrink-0 text-xl font-bold ${o.active ? 'text-brand' : 'text-bark'}`}>{o.value}</span>
              <span className="flex-1 leading-snug"><b className="block font-semibold">{o.title}</b><span className="text-bark">{o.detail}</span></span>
              {o.active && <span className="rounded-full bg-amber px-2.5 py-0.5 text-sm font-semibold">Now</span>}
            </li>
          ))}
        </ul>
      </section>

      <section className="px-5 pt-9">
        <h2 className="text-2xl font-bold">Find us</h2>
        <ul className="mt-3 space-y-3">
          {branches.map((b) => (
            <li key={b.id} className="flex gap-3">
              <MapPin className={`mt-0.5 shrink-0 ${b.open ? 'text-brand' : 'text-bark'}`} />
              <span className="leading-snug"><b className="block font-semibold">{b.name}</b><span className="text-bark">{b.address}{b.open && <><br />Every day, {hours.label}</>}</span></span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
