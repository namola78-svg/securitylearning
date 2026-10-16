# UI Component Inventory

Source components live in `web/components/ui/`. This is a small, locally owned shadcn/ui style source setup (`components.json`, New York style metadata); no separate UI runtime framework is added.

| Component | File | Use |
|---|---|---|
| Button | `web/components/ui/button.tsx` | Primary, secondary, ghost, and danger actions |
| Card | `web/components/ui/card.tsx` | Semantic section card surface |
| Badge | `web/components/ui/badge.tsx` | Category and demo labels |
| Progress | `web/components/ui/progress.tsx` | Accessible labelled progress bar |
| Input | `web/components/ui/input.tsx` | Shared native input primitive |
| Site shell | `web/components/site-shell.tsx` | Desktop/mobile navigation, skip link, header |
| Dashboard | `web/components/dashboard.tsx` | Course overview, progress, review queue |
| Learning actions | `web/components/learning-actions.tsx` | Local state, flashcards, quiz scoring, exam flow |
| Page intro | `web/components/page-intro.tsx` | Shared route heading |

Iconify class names are static `icon-[lucide--...]` classes. The `@iconify-json/lucide` icon data is bundled at build time; the UI does not fetch icons at runtime. Components are authored for this independent MVP. License metadata was checked from the package registry: shadcn CLI package `MIT` (not included as a runtime dependency), `@iconify/tailwind4` `MIT`, and `@iconify-json/lucide` `ISC`. Review package metadata and license files when dependency versions change.
