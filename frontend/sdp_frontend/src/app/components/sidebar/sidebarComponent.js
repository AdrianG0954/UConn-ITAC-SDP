"use client"; // The directive must be at the very top
import { useContext } from "react";
import { GlobalDataContext } from "@/data/globalData";
import { MAIN_CONTENT_PAGE } from "@/data/mainContentPages";
import SelectorButton from "./selectorButton";

export default function SideBarComponent() {
  const { MainContentPage, setMainContentPage, isAdmin } =
    useContext(GlobalDataContext);
  const tabPages = isAdmin
    ? [
        MAIN_CONTENT_PAGE.BILL_UPLOAD,
        MAIN_CONTENT_PAGE.ADMIN_VIEW,
      ]
    : [MAIN_CONTENT_PAGE.BILL_UPLOAD];
  return (
    <>
      <div className="bg-foreground h-full w-46 flex items-center flex-col border-r-2 border-darker_foregrund">
        <div className="flex flex-col space-y-8 mt-10">
          {tabPages.map((tab) => (
            <SelectorButton
              key={tab}
              tab={tab}
              MainContentPage={MainContentPage}
              setMainContentPage={setMainContentPage}
            ></SelectorButton>
          ))}
        </div>
      </div>
    </>
  );
}
