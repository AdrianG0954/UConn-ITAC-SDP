# SDP frontend (Next.js)

## Run locally

```bash
npm install
npm run dev
```

Open the app URL shown in the terminal (default [http://localhost:3000](http://localhost:3000)). The UI expects a backend API; default base URL is set in [`src/data/globalData.js`](src/data/globalData.js) (`baseURL`, currently `http://127.0.0.1:8080`).

## Navigation model

Main views (Dashboard, Bill Upload, Account Settings, Admin View) are **not** separate Next.js routes for the authenticated shell. `GlobalDataProvider` exposes `MainContentPage` and `setMainContentPage`. The sidebar and header change that string; [`src/app/components/mainContent/mainContentComponent.js`](src/app/components/mainContent/mainContentComponent.js) maps it to the correct home component. Canonical string ids live in [`src/data/mainContentPages.js`](src/data/mainContentPages.js).

Auth pages (`/login`, `/create_account`, etc.) use the `app/` file routes under [`src/app`](src/app).

## Scripts

- **`npm run dev`** — development server
- **`npm run build`** — production build
- **`npm run lint`** — ESLint on `src`
- **`npm run format`** — Prettier write on `src` and root config files
- **`npm run format:check`** — Prettier check only (CI-friendly)
