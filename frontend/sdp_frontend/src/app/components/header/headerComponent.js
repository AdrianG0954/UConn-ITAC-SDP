"use client";

import Image from "next/image";
import { useContext, useEffect, useState } from "react";
import { GlobalDataContext } from "@/data/globalData";
import { MAIN_CONTENT_PAGE } from "@/data/mainContentPages";

export default function HeaderComponent() {
  const {
    isAuthenticated,
    userFirstName,
    userLastName,
    logout,
    setMainContentPage,
  } = useContext(GlobalDataContext);

  return (
    <div className="bg-uconnBlue h-1/12 w-full headerShadow z-10">
      <div className="flex flex-row items-center justify-between h-full w-full px-4 py-2">
        <Image
          src="/uconn-wordmark-single-white.png"
          alt="UConn_Logo"
          width={150}
          height={50}
        />

        {isAuthenticated ? (
          <div className="flex flex-row items-center gap-4">
            <button
              type="button"
              onClick={() =>
                setMainContentPage(MAIN_CONTENT_PAGE.ACCOUNT_SETTINGS)
              }
              className="text-white text-sm sm:text-base rounded-md px-2 py-1 transition hover:bg-white/10"
            >
              Welcome{" "}
              <span className="font-semibold underline underline-offset-4">
                {userFirstName} {userLastName}
              </span>
            </button>
            <button
              onClick={logout}
              className="rounded-md bg-white/10 hover:bg-white/20 text-white px-3 py-2 text-sm font-medium border border-white/20"
            >
              Logout
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
