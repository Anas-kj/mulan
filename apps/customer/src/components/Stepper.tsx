import { Minus, Plus } from 'lucide-react';

export default function Stepper({ qty, min = 0, onChange, label }: { qty: number; min?: number; onChange: (n: number) => void; label: string }) {
  const btn = 'grid size-11 place-items-center rounded-full bg-petal text-brand disabled:opacity-40';
  return (
    <div className="flex items-center">
      <button className={btn} disabled={qty <= min} onClick={() => onChange(qty - 1)} aria-label={`One less ${label}`}><Minus size={18} /></button>
      <span className="w-9 text-center text-lg font-semibold tabular-nums" aria-live="polite">{qty}</span>
      <button className={btn} disabled={qty >= 20} onClick={() => onChange(qty + 1)} aria-label={`One more ${label}`}><Plus size={18} /></button>
    </div>
  );
}
