# Mulanfullcha ordering app (prototype)

React 19, TypeScript, Tailwind CSS 4, Vite.

    npm install
    npm run dev            # local development
    npm run build          # production build in dist/
    npm run build:single   # one shareable HTML file in dist-single/

## Where things are

- `src/data/menu.ts`: menu, prices (in sen), options, branches, opening hours. Set `image` on an item to use a photo instead of the drawing.
- `src/lib/offers.ts`: discount rules. One offer per bill, best one applied automatically.
- `src/lib/store.tsx`: cart, orders and name, saved in localStorage.
- `src/index.css`: brand colours and font.
- `src/screens/`, `src/components/`: the UI.

## Still a demo

- No backend, login or payment. Order status moves on a timer (`stepOf` in `store.tsx`).
- Offers run in the browser. The server must recalculate every total.
- Birthday, first-10-customers and referral rewards are shown or left out, not calculated: they need accounts and a server.
- Drink options (temperature, sweetness) are placeholders to confirm with the shop.
- Not yet a PWA: add a manifest, icons and service worker, or merge these screens into the existing app.
