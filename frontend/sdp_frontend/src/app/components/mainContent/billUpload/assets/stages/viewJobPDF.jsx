"use client";
import PDFListItem from "../pdfListItem";
import { useState } from "react";
import { CloseIcon } from "@/svg_icons";


const randomPdfUrls = [
    {
     "name": "elec_bill.pdf",
     "pdffile_url": "/elec_bill.pdf"
    },
    {
     "name": "CMP-MAY.pdf",
     "pdffile_url": "/CMP-MAY.pdf"
    }
];



export default function ViewJobPDF({uploadedPDFFiles, setPopUpView}) {
  const [pdfindex, setPDFindex] = useState(0);
  
  return (
          <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">

            <div className="h-11/12 w-3/4 flex items-center justify-center flex-row space-x-12 relative">
                  <div className="h-full w-1/6 bg-foreground border-4 rounded-lg border-darker_foregrund p-2 ">
                    <h1 className="text-text_color text-start text-2xl mb-2">Preview</h1>
                      {randomPdfUrls.map((item, index) => (
                        <PDFListItem key={index} item={item} index={index} pdfindex={pdfindex} setPDFindex={setPDFindex}></PDFListItem>
                      ))}
                  </div>

                  <iframe
                    src={randomPdfUrls[pdfindex].pdffile_url}
                    className="h-full w-4/6 bg-blue-400"
                  />
                  

                  <button onClick={() => {setPopUpView("")}}>
                      <CloseIcon color="#FFFFFF" className="fill-white absolute h-12 w-12 top-0/3 left-13/14"></CloseIcon>
                  </button>
            </div>

          </div> 
  )
}