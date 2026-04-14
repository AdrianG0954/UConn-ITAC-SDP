"use client";

import { PDFIcon } from "@/svg_icons";

export default function PdfListItem({
  item,
  index,
  setPDFindex,
  pdfindex,
  isComplete,
  hasError,
}) {
  const statusBorder = hasError
    ? "border-2 border-red-300/95"
    : isComplete
      ? "border-2 border-green-200"
      : "";

  return (
    <div
      className={[
        "mb-8 flex h-16 w-full select-none flex-col justify-center gap-1 rounded-lg border px-1",
        hasError
          ? "border-red-300 bg-red-50"
          : "border-darker_foregrund bg-foreground",
        statusBorder,
        pdfindex === index ? "smallCardShadow" : "",
      ].join(" ")}
      onClick={() => setPDFindex(index)}
    >
      <PDFIcon className="h-5 w-5"></PDFIcon>
      <h1
        className={`text-lg text-start truncate ${
          hasError ? "text-red-700" : "text-text_color"
        }`}
      >
        {item.name}
      </h1>
    </div>
  );
}
