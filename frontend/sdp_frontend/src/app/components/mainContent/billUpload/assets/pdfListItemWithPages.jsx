"use client";

export default function PDFListItemWithPages({item, index, setSubPDFindex, subPDFindex, verificationCheck}) {

  const isClicked = verificationCheck[item.PDFName]?.has(item.name);

  return (

        <div   className={` select-none min-w-20 w-fit h-12 bg-foreground border border-darker_foregrund rounded-lg
    flex  justify-center space-x-2.5 flex-col 



    ${
      isClicked ? "border-2 border-green-200" : ""
    } ${
      subPDFindex === index ? "smallCardShadow" : ""
    }


    
  `} onClick={() => setSubPDFindex(index)}>

          <h1 className="text-xs w-full text-center truncate text-text_color/40">{item.data.status}</h1>
          <h1 className="text-lg text-center truncate text-text_color">Bill {index}</h1>
        </div>

  )
}