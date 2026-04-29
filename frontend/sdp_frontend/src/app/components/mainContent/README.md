# Main Content Directory

## Purpose

Everything rendered in the primary column after login: switching between Bill Upload, Account Settings, and Admin View based on `GlobalDataContext.MainContentPage`. The largest subtree is bill upload (PDF jobs, human verification modals, job table).

## Files

### `mainContentComponent.js`

Maps `MAIN_CONTENT_PAGE` strings to home components (`BillUploadHome`, `AccountSettingsHome`, `AdminViewHome`). Unknown ids render nothing.

### `billUpload/billUploadHome.js`

Main bill workflow: dropzone, job list (filter/sort, refresh), create job with idempotency, portals for human-verify and PDF viewing. Pulls `baseURL` and headers from `GlobalDataContext` and uses `ApiClient`.

### `billUpload/assets/`

Supporting UI for the bill pipeline. See [`billUpload/assets/README.md`](billUpload/assets/README.md).

### `accountSettings/accountSettingsHome.js`

Account settings surface (reachable from the header when authenticated).

### `adminView/adminViewHome.js`

Admin-only surface; tab appears in the sidebar only when the backend reports admin access (see `globalData.js` admin probe).
