/**
 * String ids for the main app shell “page” (not Next.js routes). The sidebar and header
 * set `GlobalDataContext.MainContentPage` to one of these; `mainContentComponent` maps
 * each id to a home component. Values are user-visible tab labels where applicable.
 */
export const MAIN_CONTENT_PAGE = {
  DASHBOARD: "Dashboard",
  BILL_UPLOAD: "Bill Upload",
  ACCOUNT_SETTINGS: "Account Settings",
  ADMIN_VIEW: "Admin View",
};
