"use client";

import HeaderComponent from "./components/header/headerComponent";
import SideBarComponent from "./components/sidebar/sidebarComponent";
import MainContentComponent from "./components/mainContent/mainContentComponent";
import LoginPage from "./login/loginComponent";
import { useContext } from "react";
import { GlobalDataContext } from "@/data/globalData";

export default function Home() {
  const { isAuthenticated, authReady } = useContext(GlobalDataContext);

  return (
    <div className="w-full h-full">
      <div className="flex flex-col h-full">
        {/* Header */}
        <HeaderComponent />

        <div className="flex flex-row h-full w-full">
          {!authReady ? (
            <div className="flex w-full items-center justify-center bg-foreground text-text_color">
              <div className="rounded-xl bg-background px-6 py-4 text-sm font-medium shadow-lg">
                Loading session...
              </div>
            </div>
          ) : !isAuthenticated ? (
            <LoginPage />
          ) : (
            <>
              {/* Sidebar */}
              <SideBarComponent />

              {/* Main Content */}
              <MainContentComponent />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
