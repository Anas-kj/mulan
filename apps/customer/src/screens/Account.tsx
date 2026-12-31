import { useState } from 'react';
import { Copy, RotateCcw } from 'lucide-react';
import { Magnolia } from '../components/Art';
import { useStore } from '../lib/store';

const CODE = 'MULAN-DEMO';

export default function Account() {
  const s = useStore();
  const [copied, setCopied] = useState('');
  const copy = async () => {
    try { await navigator.clipboard.writeText(CODE); setCopied('Copied. Send it to a friend.'); }
    catch { setCopied('Copying is blocked here. Press and hold the code to copy it.'); }
  };
  const usable = s.offers.filter((o) => o.id === 'new' || o.id === 'main');
  return (
    <div className="space-y-9 px-5 pt-6 pb-32">
      <header className="flex items-center gap-4">
        <span className="grid size-18 shrink-0 place-items-center rounded-full bg-brand"><Magnolia fill="#fff" className="size-12" /></span>
        <label className="flex-1"><span className="text-bark">Your name</span>
          <input id="name" value={s.name} maxLength={24} autoComplete="given-name" onChange={(e) => s.setName(e.target.value)} className="block w-full border-b-2 border-blush bg-transparent py-1 text-2xl font-bold focus:border-brand focus:outline-none" />
        </label>
      </header>

      <section>
        <h2 className="text-2xl font-bold">Your vouchers</h2>
        <ul className="mt-3 space-y-3">
          {usable.map((o) => (
            <li key={o.id} className="flex overflow-hidden rounded-2xl bg-petal">
              <span className="grid w-28 shrink-0 place-items-center border-r-2 border-dashed border-white bg-brand p-3 text-center text-xl leading-tight font-bold text-white">{o.value}</span>
              <span className="p-4 leading-snug"><b className="block font-semibold">{o.title}</b><span className="text-bark">{o.detail}</span></span>
            </li>
          ))}
          {!usable.length && <li className="text-bark">No vouchers right now. Invite a friend to earn one.</li>}
        </ul>
      </section>

      <section className="relative overflow-hidden rounded-3xl bg-amber p-5">
        <Magnolia fill="#f9cf7f" className="absolute -right-14 -bottom-16 size-60" />
        <div className="relative">
          <h2 className="text-2xl leading-tight font-bold">RM 5 for you,<br />RM 5 for a friend</h2>
          <p className="mt-2 max-w-64">You both get it after your friend's first paid order.</p>
          <div className="mt-4 flex items-center gap-2 rounded-full bg-white p-1 pl-5">
            <span className="flex-1 text-lg font-bold select-all">{CODE}</span>
            <button onClick={copy} className="flex h-11 items-center gap-2 rounded-full bg-plum px-4 font-semibold text-white"><Copy size={17} />Copy</button>
          </div>
          <p aria-live="polite" className="mt-2 min-h-6">{copied}</p>
        </div>
      </section>

      <section>
        <h2 className="text-2xl font-bold">Birthday treats</h2>
        <ol className="mt-3 grid grid-cols-3 items-end gap-2 text-center text-white">
          {[['30%', 'All month', 'h-24 bg-bark'], ['50%', 'Your week', 'h-32 bg-brand-deep'], ['70%', 'The day', 'h-40 bg-brand']].map(([p, t, c]) => (
            <li key={t} className={`flex flex-col justify-end rounded-2xl p-3 ${c}`}><b className="text-3xl leading-none">{p}</b><span>{t}</span></li>
          ))}
        </ol>
        <p className="mt-2 text-bark">Off your whole bill.</p>
      </section>

      <section className="border-t border-blush pt-4">
        <p className="text-bark">This is a demo. Orders stay on this device and are not sent to the shop.</p>
        <button onClick={s.reset} className="mt-2 flex h-11 items-center gap-2 font-semibold text-brand"><RotateCcw size={18} />Reset the demo</button>
      </section>
    </div>
  );
}
