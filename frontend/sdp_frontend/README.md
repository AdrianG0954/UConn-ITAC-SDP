# Frontend (sdp_frontend)

## Purpose

Next.js UI for the bill parser: login and registration flows, authenticated shell (sidebar + main area), bill upload with human-in-the-loop verification, account settings, and admin-only views. The browser talks to the Python API with JSON over `fetch` via `ApiClient` ([`src/app/components/apiClient.js`](src/app/components/apiClient.js)).

## NOTE

Main views after login (Bill Upload, Account Settings, Admin) are **not** separate URLs. They are driven by `MainContentPage` in context—see [`src/data/mainContentPages.js`](src/data/mainContentPages.js) and [`src/app/components/mainContent/mainContentComponent.js`](src/app/components/mainContent/mainContentComponent.js). File-based routes under `src/app` are only used for auth-related pages and the root shell.


## Where the docs live

- [`src/app/README.md`](src/app/README.md) — App Router entry, root page, auth routes, layout.
- [`src/data/README.md`](src/data/README.md) — global context, page ids, idempotency helpers.
- [`src/app/components/mainContent/README.md`](src/app/components/mainContent/README.md) — bill upload, admin, account settings.
- [`src/app/components/mainContent/billUpload/assets/README.md`](src/app/components/mainContent/billUpload/assets/README.md) — bill upload UI buckets (stages, cards, verify, modals, hooks, utils).

## Files

### `package.json`

Dependencies and scripts (`dev`, `build`, `start`, `lint`, `format`, `format:check`).

### `next.config.mjs`

Next config; `images.unoptimized` is set for simpler deployment with `next/image`.

### `jsconfig.json`

Path alias `@/*` → `./src/*`.

### `src/app/layout.js`

Root layout: wraps children with `GlobalDataProvider` and `AdminViewDataProvider`.

### `src/app/page.js`

Root route: header, then login **or** sidebar + `MainContentComponent` depending on `authReady` / `isAuthenticated`.

### `Dockerfile` (parent directory)

[`../Dockerfile`](../Dockerfile) — multi-stage context from `frontend/`; copies this package and passes `NEXT_PUBLIC_DOMAIN_NAME_URL` at build time. Full stack: repo root `README.md` and `docker-compose.yml`.

## Run locally

```bash
npm install
npm run dev
```

Common scripts:

- `npm run dev` — start the local development server.
- `npm run build` — create the production build.
- `npm run start` — run the production build locally.
- `npm run lint` — run ESLint on `src`.
- `npm run format` — format code with Prettier.
- `npm run format:check` — check formatting without changing files.

Default dev URL: [http://localhost:3000](http://localhost:3000). Set `NEXT_PUBLIC_DOMAIN_NAME_URL` in your root `.env` file so the frontend points to your backend API (see [`src/data/globalData.js`](src/data/globalData.js)); if unset, it defaults to `http://127.0.0.1:80`.

## Environment

`NEXT_PUBLIC_DOMAIN_NAME_URL` — backend origin (no path suffix), baked in at **build** time for production images.
