import { useState } from 'react';
import { optionGroups, type Item } from '../data/menu';
import { rm } from '../lib/offers';
import { useStore } from '../lib/store';
import { ItemArt } from './Art';
import Sheet from './Sheet';
import Stepper from './Stepper';

export default function ItemSheet({ item, onClose }: { item: Item; onClose: () => void }) {
  const { add } = useStore();
  const groups = optionGroups[item.options];
  const [picked, setPicked] = useState<number[]>(groups.map(() => 0));
  const [qty, setQty] = useState(1);
  const chosen = groups.map((g, i) => g.choices[picked[i]]);
  const extra = chosen.reduce((s, c) => s + c.extra, 0);

  return (
    <Sheet label={item.name} onClose={onClose}>
      <div className="overflow-y-auto">
        <div className="grid h-52 place-items-center bg-blush"><ItemArt item={item} className="h-44" /></div>
        <div className="space-y-6 p-5">
          <div>
            <h2 className="text-2xl leading-tight font-bold">{item.name}</h2>
            <p className="mt-1 text-bark">{item.blurb}</p>
          </div>
          {groups.map((g, gi) => (
            <fieldset key={g.key}>
              <legend className="mb-2 font-semibold">{g.label}</legend>
              <div className="flex flex-wrap gap-2">
                {g.choices.map((c, ci) => (
                  <label key={c.name} className="cursor-pointer rounded-full bg-petal px-4 py-2.5 has-checked:bg-plum has-checked:text-white has-focus-visible:outline-3 has-focus-visible:outline-amber">
                    <input type="radio" name={g.key} className="sr-only" checked={picked[gi] === ci} onChange={() => setPicked(picked.map((p, i) => (i === gi ? ci : p)))} />
                    {c.name}{c.extra > 0 && ` +${rm(c.extra)}`}
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
        </div>
      </div>
      <div className="flex items-center gap-4 border-t border-blush p-4">
        <Stepper qty={qty} min={1} onChange={setQty} label={item.name} />
        <button
          onClick={() => { add(item.id, chosen.map((c) => c.name), extra, qty); onClose(); }}
          className="h-13 flex-1 rounded-full bg-brand text-lg font-semibold text-white active:bg-brand-deep"
        >Add for {rm((item.price + extra) * qty)}</button>
      </div>
    </Sheet>
  );
}
