"use client";

import { PDFIcon } from "@/svg_icons";

export default function PDFListItem({
  item,
  index,
  setPDFindex,
  pdfindex,
  isComplete,
}) {
  return (
    <div
      className={`mb-8 flex h-16 w-full select-none flex-col justify-center gap-1 rounded-lg border border-darker_foregrund bg-foreground px-1 ${
        isComplete ? "border-2 border-green-200" : ""
      } ${pdfindex === index ? "smallCardShadow" : ""}`}
      onClick={() => setPDFindex(index)}
    >
      <PDFIcon className="h-5 w-5"></PDFIcon>
      <h1 className="text-lg text-start truncate text-text_color">
        {item.name}
      </h1>
    </div>
  );
}
