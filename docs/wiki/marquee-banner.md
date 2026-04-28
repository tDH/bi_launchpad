# Marquee banner

**Purpose:** a full-width scrolling announcement ticker at the very top of the home page, providing platform news and tips without consuming permanent screen space.
**Status:** shipped (iter 2 session).
**Last reviewed:** 2026-04-28.

## Appearance

A dark slate strip (`bg-slate-800`) with orange text (`text-orange-300`). Sits above the hero section as the first visible element on the page. Text scrolls continuously from right to left. Hovering pauses the scroll for readability.

A ✕ button on the right edge of the strip dismisses the banner. A small "📢 Show announcements" pill button replaces it when dismissed, allowing the user to restore the banner at any time.

## Toggle behaviour

- **State storage:** `localStorage` key `"marquee-banner"`. Value is `"hidden"` when dismissed, or absent/`"visible"` when shown.
- The preference persists across page reloads and browser sessions.
- Initial state on first visit: visible.

## Animation

CSS keyframe `marquee` defined in `web/tailwind.config.js`:

```js
keyframes: {
  marquee: {
    from: { transform: 'translateX(0%)' },
    to:   { transform: 'translateX(-50%)' },
  },
},
animation: {
  marquee: 'marquee 35s linear infinite',
},
```

The message list is **duplicated** in the render (`[...MESSAGES, ...MESSAGES]`), making the inner div exactly 2× the message content width. The animation moves the div by `-50%` of its own width, which is exactly one copy's worth — creating a seamless infinite loop with no visible jump.

## Updating messages

Messages are a hardcoded array at the top of `web/src/components/MarqueeBanner.tsx`:

```tsx
const MESSAGES = [
  "🟠 Welcome to ABI Launchpad...",
  // add or edit lines here
];
```

No backend changes, API calls, or migrations are needed to update the content — edit the array and redeploy the frontend. This is intentional: announcements are rare and managed by the BI team directly in code.

If dynamic/CMS-driven messages are needed in future, the component could fetch from a new API endpoint while keeping the same render logic.

## Implementation pointers

- Component: [`web/src/components/MarqueeBanner.tsx`](../../web/src/components/MarqueeBanner.tsx)
- Animation config: [`web/tailwind.config.js`](../../web/tailwind.config.js)
- Rendered in: [`web/src/pages/HomePage.tsx`](../../web/src/pages/HomePage.tsx) — above the hero `<section>`

## Related pages

- [`home-page.md`](home-page.md) — layout context
