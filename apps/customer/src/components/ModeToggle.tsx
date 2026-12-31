import { useStore } from '../lib/store';

export default function ModeToggle() {
  const { mode, setMode } = useStore();
  return (
    <div role="group" aria-label="How you want your order" className="flex rounded-full bg-petal p-1">
      {(['Takeaway', 'Dine-in'] as const).map((m) => (
        <button key={m} aria-pressed={mode === m} onClick={() => setMode(m)} className="h-11 flex-1 rounded-full px-4 font-semibold text-bark aria-pressed:bg-plum aria-pressed:text-white">{m}</button>
      ))}
    </div>
  );
}
