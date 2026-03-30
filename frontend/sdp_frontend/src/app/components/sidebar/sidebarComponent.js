'use client'; // The directive must be at the very top
import Image from "next/image";
import { useContext } from "react";
import { GlobalDataContext } from "@/data/globalData";
import SelectorButton from "./selectorButton";

export default function SideBarComponent() {
  const { MainContentPage, setMainContentPage, isAdmin } = useContext(GlobalDataContext);
  const tabPages = isAdmin
    ? ["Dashboard", "Bill Upload", "Bill Library", "Admin View"]
    : ["Dashboard", "Bill Upload", "Bill Library"];
  return (
    <>
      <div className="bg-foreground h-full w-46 flex items-center flex-col border-r-2 border-darker_foregrund">
        <div className="w-[150px] h-[76px] mt-2 cursor-pointer mb-8">
          <Image src="/ITAC_LOGO.png" alt="Itac_Logo" width={150} height={50} />
        </div>

        <div className="flex flex-col space-y-8">

          {tabPages.map(tab => (
            <SelectorButton key={tab} tab={tab} MainContentPage={MainContentPage} setMainContentPage={setMainContentPage}></SelectorButton>
          ))}

        </div>
      </div>
    </>
  );
}
