import type { ArtSpec } from '../components/Art';

/** All prices are in sen, so totals never hit floating point errors. */
export type Item = {
  id: string;
  name: string;
  blurb: string;
  price: number;
  cat: CategoryId;
  options: 'drink' | 'main' | 'none';
  moods: Mood[];
  art: ArtSpec;
  /** Set this to a photo URL to replace the drawing. */
  image?: string;
  soldOut?: boolean;
};

export const categories = [
  { id: 'wellness', name: 'Wellness Tea' },
  { id: 'milk', name: 'Milk Tea' },
  { id: 'fruit', name: 'Fruit Tea' },
  { id: 'herbal', name: 'Herbal Tea' },
  { id: 'coffee', name: 'Coffee' },
  { id: 'noodles', name: 'Noodles' },
  { id: 'main', name: 'Main Dish' },
  { id: 'sticky', name: 'Sticky Rice' },
  { id: 'rice', name: 'Rice & Sides' },
] as const;
export type CategoryId = (typeof categories)[number]['id'];

export const moods = ['Refreshing', 'Warming', 'Floral', 'Fruity', 'Filling'] as const;
export type Mood = (typeof moods)[number];

const cup = (a: string, b: string, garnish?: string): ArtSpec => ({ kind: 'cup', a, b, garnish });
const mug = (a: string, b: string, garnish?: string): ArtSpec => ({ kind: 'mug', a, b, garnish });
const bowl = (a: string, b: string, garnish?: string): ArtSpec => ({ kind: 'bowl', a, b, garnish });
const plate = (a: string, b: string, garnish?: string): ArtSpec => ({ kind: 'plate', a, b, garnish });

type Row = [string, string, string, number, Item['options'], Mood[], ArtSpec, boolean?];
const rows: Record<CategoryId, Row[]> = {
  wellness: [
    ['better', 'Better With You', 'Bright citrus and honey over tea', 1180, 'drink', ['Refreshing', 'Fruity'], cup('#ffc43d', '#e2571e', '#ff9d2e')],
    ['smooth', 'Smooth Sailing', 'Gentle, rounded and warming', 1180, 'drink', ['Warming'], cup('#ffd166', '#d9732b', '#f6e3a1')],
    ['dreams', 'Sweet Dreams', 'A mellow red cup for the evening', 1180, 'drink', ['Warming'], cup('#ff8552', '#b3121f', '#d9263a')],
    ['allgood', 'All Things Good', 'The full house blend', 1280, 'drink', ['Refreshing'], cup('#ffb347', '#a83a16', '#d9263a')],
  ],
  milk: [
    ['oolong-peach', 'Oolong Peach Milk Tea', 'Roasted oolong with a soft peach finish', 1190, 'drink', ['Fruity'], cup('#fbe3cf', '#cf8a5b', '#ffab91')],
    ['jasmine-milk', 'Jasmine Milk Tea', 'Fragrant jasmine and creamy milk', 1290, 'drink', ['Floral'], cup('#fff6e3', '#dcb887', '#ffffff')],
    ['osmanthus-milk', 'Osmanthus & Cassia Milk Tea', 'Golden blossom, warm spice', 1290, 'drink', ['Floral', 'Warming'], cup('#fff0cf', '#c98f45', '#ffc43d')],
  ],
  fruit: [
    ['orange', 'Orange Fruit Tea', 'Sunny orange, lightly tangy', 1390, 'drink', ['Refreshing', 'Fruity'], cup('#ffd23f', '#f4771f', '#ff9d2e')],
    ['peach', 'Peach Fruit Tea', 'Juicy peach over fragrant tea', 1390, 'drink', ['Refreshing', 'Fruity'], cup('#ffd3b8', '#f0705a', '#ff9e80')],
    ['pineapple', 'Pineapple Passion Fruit Tea', 'Tropical, sharp and sweet', 1390, 'drink', ['Refreshing', 'Fruity'], cup('#ffe45e', '#eba010', '#ffd21f')],
  ],
  herbal: [
    ['snowpear', 'Snow Pear & Fig Tea', 'Glehnia root, snow pear and fig', 890, 'drink', ['Warming'], mug('#f7e2a4', '#d8a24a', '#fdf6d8')],
    ['luohan', 'Luo Han Guo Pear Tea', 'Monk fruit and sweet pear', 890, 'drink', ['Refreshing'], mug('#d99a55', '#8a4a20', '#f3e3b0')],
    ['mulberry', 'Mulberry Black Goji Tea', 'Deep berry colour, gently tangy', 890, 'drink', ['Fruity'], mug('#a83f77', '#4a1440', '#2f0d2c')],
  ],
  coffee: [
    ['americano', 'Americano', 'Clean, roasted, hot or iced', 890, 'drink', ['Refreshing'], cup('#6d3a20', '#26100a')],
    ['jasmine-latte', 'Jasmine Latte', 'Espresso, milk and jasmine', 1490, 'drink', ['Floral'], cup('#8a5230', '#f7e9d7', '#ffffff')],
    ['osmanthus-latte', 'Osmanthus Latte', 'Espresso, milk and osmanthus', 1490, 'drink', ['Floral'], cup('#9a5a2b', '#fbe7c3', '#ffc43d')],
  ],
  noodles: [
    ['fish', 'Fish Are Meant to Be', 'Sour, spicy sardine broth', 980, 'none', ['Filling', 'Warming'], bowl('#e2572b', '#fbe6b4', '#58a05c')],
    ['thai', 'Thai Love You', 'Tangy, mildly spicy Thai style', 980, 'none', ['Filling'], bowl('#f08a24', '#fbe6b4', '#d9263a')],
    ['mee', 'Mee You Again', 'Savoury Ipoh-style broth', 1480, 'none', ['Filling', 'Warming'], bowl('#d9a14e', '#fdf1d0', '#58a05c')],
    ['prawn', 'Prawn to Meet You Again', 'Rich prawn broth', 1480, 'none', ['Filling'], bowl('#d2431f', '#fbe6b4', '#ff9e80')],
  ],
  main: [
    ['kicap', 'Ayam Kicap', 'Chicken braised in savoury soy', 880, 'main', ['Filling'], plate('#5a2413', '#8a3b1c', '#58a05c')],
    ['cendawan', 'Ayam Cendawan', 'Chicken in mushroom sauce', 980, 'main', ['Filling'], plate('#c79a6b', '#8f5f3a', '#f3e3cf')],
    ['kari', 'Kari Ayam', 'Chicken in fragrant curry', 1080, 'main', ['Filling', 'Warming'], plate('#e39a1f', '#b8580f', '#d9263a')],
    ['rendang', 'Rendang Ayam', 'Slow-cooked with coconut and lemongrass', 1080, 'main', ['Filling'], plate('#8f4a1c', '#5c2a10', '#58a05c')],
  ],
  sticky: [
    ['berry', 'Berry No Worries', 'Strawberry sticky rice', 1480, 'none', ['Fruity'], plate('#fff7f2', '#fbdfe3', '#e0304a'), true],
    ['mango', 'Mango Chill Moment', 'Ripe mango sticky rice', 1480, 'none', ['Fruity'], plate('#fffaf0', '#fdeccb', '#ffb01f')],
    ['purple', 'Purplely Yours', 'Mulberry and blueberry sticky rice', 1480, 'none', ['Fruity'], plate('#f3e4f5', '#d9b9e0', '#5b2a86')],
  ],
  rice: [
    ['nasi', 'Nasi', 'Steamed white rice', 580, 'none', [], plate('#ffffff', '#f2ebe4')],
    ['pulut', 'Pulut Kuning', 'Turmeric glutinous rice', 580, 'none', [], plate('#ffd23f', '#f0b019', '#58a05c')],
    ['lemak', 'Nasi Lemak', 'Coconut rice, a local classic', 580, 'none', [], plate('#fffdf5', '#f2e7cd', '#d9263a'), true],
    ['sungai', 'Mee Sungai Lembing', 'Plain springy noodles', 480, 'none', [], bowl('#f6e2ad', '#fdf1d0'), true],
  ],
};

export const items: Item[] = categories.flatMap(({ id: cat }) =>
  rows[cat].map(([id, name, blurb, price, options, moods, art, soldOut]) => ({ id, cat, name, blurb, price, options, moods, art, soldOut })),
);
export const itemById = new Map(items.map((i) => [i.id, i]));

export const optionGroups = {
  drink: [
    { key: 'temp', label: 'Temperature', choices: [{ name: 'Iced', extra: 0 }, { name: 'Hot', extra: 0 }] },
    { key: 'sugar', label: 'Sweetness', choices: ['Regular', 'Less', 'Slight', 'None'].map((n) => ({ name: n === 'None' ? 'No sugar' : `${n} sweet`, extra: 0 })) },
  ],
  main: [{ key: 'side', label: 'Add a side', choices: [{ name: 'No side', extra: 0 }, { name: 'With rice', extra: 280 }, { name: 'With noodles', extra: 280 }] }],
  none: [],
} as const;

export const branches = [
  { id: 'bell', name: 'Bell Avenue', address: 'Sunsuria City, Kota Warisan, 43900 Sepang', open: true },
  { id: 'genting', name: 'Genting Highlands', address: 'Coming soon', open: false },
  { id: 'genting2', name: 'Genting Highlands 2', address: 'Coming soon', open: false },
];
export const hours = { from: 11 * 60 + 30, to: 23 * 60 + 30, label: '11:30–23:30' };
