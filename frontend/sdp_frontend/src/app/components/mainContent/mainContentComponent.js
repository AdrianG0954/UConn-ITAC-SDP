"use client";
import { useContext } from "react";
import { GlobalDataContext } from "@/data/globalData";

import BillUploadHome from "./billUpload/billUploadHome";
import DashboardHome from "./dashboard/dashboardHome";
import AdminViewHome from "./adminView/adminViewHome";
import AccountSettingsHome from "./accountSettings/accountSettingsHome";

export default function MainContentComponent() {
  const { MainContentPage } = useContext(GlobalDataContext);

  return (
    <>
      {MainContentPage === "Dashboard" ? (
        <DashboardHome />
      ) : MainContentPage === "Bill Upload" ? (
        <BillUploadHome />
      ) : MainContentPage === "Account Settings" ? (
        <AccountSettingsHome />
      ) : (
        <AdminViewHome />
      )}
    </>
  );
}
