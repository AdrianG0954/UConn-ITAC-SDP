"use client";

/**
 * Main content area for the authenticated shell. The active view is
 * `GlobalDataContext.MainContentPage` (string id); the sidebar and header call
 * `setMainContentPage`. This is not Next.js file-based routing—see `mainContentPages.js`.
 */

import { useContext } from "react";
import { GlobalDataContext } from "@/data/globalData";
import { MAIN_CONTENT_PAGE } from "@/data/mainContentPages";

import BillUploadHome from "./billUpload/billUploadHome";
import DashboardHome from "./dashboard/dashboardHome";
import AdminViewHome from "./adminView/adminViewHome";
import AccountSettingsHome from "./accountSettings/accountSettingsHome";

const MAIN_VIEWS = {
  [MAIN_CONTENT_PAGE.DASHBOARD]: DashboardHome,
  [MAIN_CONTENT_PAGE.BILL_UPLOAD]: BillUploadHome,
  [MAIN_CONTENT_PAGE.ACCOUNT_SETTINGS]: AccountSettingsHome,
  [MAIN_CONTENT_PAGE.ADMIN_VIEW]: AdminViewHome,
};

export default function MainContentComponent() {
  const { MainContentPage } = useContext(GlobalDataContext);

  const View = MAIN_VIEWS[MainContentPage];

  if (!View) {
    return null;
  }

  return <View />;
}
