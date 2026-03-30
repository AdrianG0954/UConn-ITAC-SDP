"use client";
import { PDFIcon } from "@/svg_icons";
import { useState } from "react";



export default function PDFListItem({item, index, setPDFindex, pdfindex, isComplete}) {
  return (

        <div   className={` select-none w-full h-16 bg-foreground border border-darker_foregrund rounded-lg
    flex justify-center space-x-2.5 flex-col mb-8
    ${
      isComplete ? "border-2 border-green-200" : ""
    } ${
      pdfindex === index ? "smallCardShadow" : ""
    }

  `} onClick={() => setPDFindex(index)}>
          <PDFIcon className="h-5 w-5"></PDFIcon>
          <h1 className="text-lg text-start truncate text-text_color">{item.name}</h1>
        </div>
  )
}