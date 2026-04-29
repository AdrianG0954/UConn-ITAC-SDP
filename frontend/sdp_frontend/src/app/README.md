# App Directory

## Purpose

Next.js App Router tree: root layout and home page, plus a few route segments for account lifecycle. Most authenticated UX still lives under the single `/` tree with client-side view switching (see [`components/mainContent/README.md`](components/mainContent/README.md)).

## Files

### `layout.js`

Root HTML shell, global CSS import, and providers (`GlobalDataProvider`, `AdminViewDataProvider`).

### `page.js`

Client component: full-height layout with `HeaderComponent`. Until `authReady`, shows a loading state; if not authenticated, renders `login/loginComponent.js`; otherwise sidebar + `MainContentComponent`.

### `globals.css`

Global styles and Tailwind entry.

### `login/loginComponent.js`

Login form and session handoff for users visiting `/` while logged out.

### `create_account/page.js`

Registration route.

### `forgot_password/page.js`

Forgot-password request route.

### `reset_password/page.js`

Password reset completion route.

### `components/`

Reusable UI: header, sidebar, `ApiClient`, and [`mainContent/`](components/mainContent/README.md) (bill upload, admin, settings).
