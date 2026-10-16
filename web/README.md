# SecurityLearning MVP

Local synthetic-data MVP for seven security and IT learning programmes.

## Requirements

- Node.js 20.9 or later (validated with Node 24.19.0)
- npm

## Run locally

```powershell
npm ci
npm run dev
```

Open `http://localhost:3000`. The app has no server, account, or database integration. Learner interaction state is kept in browser local storage and can be cleared with the browser's site data controls.

## Quality checks

```powershell
npm run typecheck
npm test
npm run lint
npm run build
npm run start
# In another terminal, with the app listening at localhost:3000:
npm run test:browser
```

The browser check uses installed Chrome or Edge. Set `CHROME_PATH` if its executable is elsewhere, or `BASE_URL` to target a different local server. It checks mobile and desktop widths, keyboard skip navigation, and WCAG 2.1 AA rules for key screens.

See the repository-root `IMPLEMENTATION_REPORT.md` and related contracts for scope, route and data details.
