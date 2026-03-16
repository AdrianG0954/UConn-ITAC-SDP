import Image from "next/image";

export default function HeaderComponent() {
  return (
    <>
        <div className="row-start-1 col-span-6 bg-uconnBlue h-1/12 w-full headerShadow z-10">
            <div className="flex flex-row justify-ends items-center  h-full w-full px-4 py-2 ">
                <Image src="/uconn-wordmark-single-white.png" alt="UConn_Logo" width={150} height={50} />
            </div>
        </div>
    </>
  );
}