# Data Directory

## Purpose

Client-side shared state and small helpers used across the shell: React context for session and navigation, canonical string ids for the main content “tab,” and idempotency keys for job creation.

## Files

### `globalData.js`

`GlobalDataProvider` and `GlobalDataContext`. Hydrates token and profile fields from `localStorage`, sets `baseURL` from `NEXT_PUBLIC_DOMAIN_NAME_URL` (fallback `http://127.0.0.1:80`), merges `Authorization` into API calls, exposes upload caps (`maxUploadLimit`, `maxPdfSize`), `MainContentPage` / `setMainContentPage`, `isAdmin`, `authReady`, and `logout`. Listens for `auth-expired` (from `ApiClient` on 401) to clear session. Validates token with `GET /user/me` and admin flag with `GET /admin/users`.

### `mainContentPages.js`

Exports `MAIN_CONTENT_PAGE` string constants (labels used as ids) for the authenticated main area. Sidebar and header set these via `setMainContentPage`; `mainContentComponent` maps them to React views.

### `adminViewData.js`

`AdminViewDataProvider` scaffold—context value is currently `{}` for future admin-wide UI state.

### `idempotencyKeys.js`

Helpers to build idempotency keys when creating jobs from the bill upload flow so duplicate submits do not create duplicate jobs.
