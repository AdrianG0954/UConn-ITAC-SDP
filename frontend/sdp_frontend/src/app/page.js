
"use client";

import HeaderComponent from "./components/header/headerComponent";
import SideBarComponent from "./components/sidebar/sidebarComponent";
import MainContentComponent from "./components/mainContent/mainContentComponent";
import LoginPage from "./login/loginComponent";
import { useState } from "react";

export default function Home() {

  const [LoginSuccess, setLoginSuccess] = useState(false);

  return (
    <div className="w-full h-full">

      <div className="flex flex-col h-full">
        {/* Header */}
        <HeaderComponent />

        <div className="flex flex-row h-full w-full">

        {!LoginSuccess ? (
          <LoginPage setLoginSuccess={setLoginSuccess}/>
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
