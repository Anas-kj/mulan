import { useId } from 'react';
import type { Item } from '../data/menu';

export type ArtSpec = { kind: 'cup' | 'mug' | 'bowl' | 'plate'; a: string; b: string; garnish?: string };

/** One magnolia: the brand motif (木兰 = magnolia). */
export function Magnolia({ className, fill = 'currentColor' }: { className?: string; fill?: string }) {
  return (
    <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
      {[0, 60, 120, 180, 240, 300].map((r) => (
        <path key={r} d="M50 50C34 38 35 14 50 4c15 10 16 34 0 46Z" fill={fill} opacity={r % 120 ? 0.75 : 1} transform={`rotate(${r} 50 50)`} />
      ))}
      <circle cx="50" cy="50" r="8" fill="#f2b13c" />
    </svg>
  );
}

const Slice = ({ x, y, r, c }: { x: number; y: number; r: number; c: string }) => (
  <g transform={`translate(${x} ${y})`}>
    <circle r={r} fill={c} />
    <circle r={r * 0.8} fill="#fff" opacity=".45" />
    {[0, 60, 120].map((d) => <path key={d} d={`M${-r * 0.75} 0H${r * 0.75}`} stroke={c} strokeWidth="1.6" transform={`rotate(${d})`} />)}
  </g>
);

export function Art({ a, b, garnish, kind, className }: ArtSpec & { className?: string }) {
  const id = 'a' + useId().replace(/\W/g, '');
  const grad = (
    <linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset=".15" stopColor={a} /><stop offset=".95" stopColor={b} /></linearGradient>
  );
  if (kind === 'cup') {
    return (
      <svg viewBox="0 0 120 150" className={className} aria-hidden="true">
        <defs>{grad}<clipPath id={id + 'c'}><path d="M27 42h66l-9 94q-1 8-9 8H45q-8 0-9-8Z" /></clipPath></defs>
        <path d="m66 40 10-36" stroke="#c8102e" strokeWidth="6" strokeLinecap="round" />
        <g clipPath={`url(#${id}c)`}>
          <path d="M20 42h80v104H20Z" fill="#fff" opacity=".75" />
          <path d="M20 52h80v94H20Z" fill={`url(#${id})`} />
          {[[33, 50, 12], [55, 46, -14], [74, 54, 20], [46, 66, 30]].map(([x, y, r], i) => (
            <rect key={i} x={x} y={y} width="17" height="17" rx="4" fill="#fff" opacity=".42" transform={`rotate(${r} ${x + 8} ${y + 8})`} />
          ))}
          {garnish && <><Slice x={38} y={82} r={12} c={garnish} /><Slice x={84} y={76} r={11} c={garnish} /><Slice x={56} y={134} r={10} c={garnish} /></>}
          <path d="M34 42h9l8 104h-8Z" fill="#fff" opacity=".28" />
        </g>
        <path d="M23 36q0-5 5-5h64q5 0 5 5v3q0 4-5 4H28q-5 0-5-4Z" fill="#fff" />
        <path d="M23 39q0 4 5 4h64q5 0 5-4Z" fill="#35101d" opacity=".12" />
        <circle cx="61" cy="104" r="17" fill="#fff" />
        <svg x="48" y="91" width="26" height="26" viewBox="0 0 100 100"><g fill="#c8102e">{[0, 60, 120, 180, 240, 300].map((r) => <path key={r} d="M50 50C34 38 35 14 50 4c15 10 16 34 0 46Z" opacity={r % 120 ? 0.7 : 1} transform={`rotate(${r} 50 50)`} />)}</g></svg>
      </svg>
    );
  }
  if (kind === 'mug') {
    return (
      <svg viewBox="0 0 120 150" className={className} aria-hidden="true">
        <defs>{grad}</defs>
        <path d="M88 66h8a16 16 0 0 1 0 38h-9" fill="none" stroke="#fff" strokeWidth="8" />
        <path d="M22 48h68v72q0 18-18 18H40q-18 0-18-18Z" fill="#fff" opacity=".85" />
        <path d="M28 60h56v58q0 14-14 14H42q-14 0-14-14Z" fill={`url(#${id})`} />
        {garnish && <><Slice x={44} y={64} r={10} c={garnish} /><Slice x={67} y={67} r={8} c={garnish} /></>}
        <path d="M34 70h7v46q-7-2-7-10Z" fill="#fff" opacity=".35" />
        <path d="M44 36q-7-9 0-17t0-15M66 36q-7-9 0-17t0-15" fill="none" stroke="#fff" strokeWidth="4" strokeLinecap="round" opacity=".8" />
      </svg>
    );
  }
  if (kind === 'bowl') {
    return (
      <svg viewBox="0 0 150 150" className={className} aria-hidden="true">
        <path d="M94 12 62 78M108 16 70 80" stroke="#76515d" strokeWidth="5" strokeLinecap="round" />
        <path d="M10 72h130q-3 44-40 60H50Q13 116 10 72Z" fill="#c8102e" />
        <path d="M20 92q50 18 110 0" stroke="#fff" strokeWidth="4" fill="none" opacity=".5" />
        <ellipse cx="75" cy="72" rx="65" ry="21" fill="#fff" />
        <ellipse cx="75" cy="73" rx="57" ry="16" fill={a} />
        {[0, 1, 2, 3].map((i) => <path key={i} d={`M${34 + i * 5} ${70 + i * 3}q18-13 36 0t${38 - i * 5} 0`} stroke={b} strokeWidth="4" fill="none" strokeLinecap="round" />)}
        {garnish && <><circle cx="50" cy="66" r="6" fill={garnish} /><circle cx="98" cy="79" r="7" fill={garnish} /><circle cx="88" cy="66" r="4" fill={garnish} /></>}
        <ellipse cx="108" cy="69" rx="11" ry="8" fill="#fff" /><circle cx="108" cy="69" r="4.5" fill="#f2b13c" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 150 150" className={className} aria-hidden="true">
      <ellipse cx="75" cy="96" rx="68" ry="34" fill="#35101d" opacity=".12" />
      <ellipse cx="75" cy="88" rx="68" ry="34" fill="#fff" />
      <ellipse cx="75" cy="88" rx="52" ry="24" fill="#f5d3d9" />
      <path d="M31 86q4-42 44-42t44 42q-10 18-44 18T31 86Z" fill={b} />
      <path d="M38 78q8-28 36-28t36 26q-14 12-36 12T38 78Z" fill={a} />
      <path d="M52 64q8-8 18-8" stroke="#fff" strokeWidth="5" strokeLinecap="round" opacity=".45" fill="none" />
      {garnish && <><circle cx="62" cy="80" r="7" fill={garnish} /><circle cx="82" cy="66" r="6" fill={garnish} /><circle cx="98" cy="82" r="7" fill={garnish} /></>}
    </svg>
  );
}

export const ItemArt = ({ item, className }: { item: Item; className?: string }) =>
  item.image ? <img src={item.image} alt="" className={`${className} object-cover`} /> : <Art {...item.art} className={className} />;
