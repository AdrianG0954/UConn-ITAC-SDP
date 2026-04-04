"use client";

import { TrashIcon } from "@heroicons/react/24/solid";

export default function PDFListItemWithPages({
  item,
  index,
  setSubPDFindex,
  subPDFindex,
  onDelete,
}) {
  const confirmed = item.data?.status === "confirmed";
  const failed =
    item.data?.error ||
    item.data?.status === "failed" ||
    Boolean(item.data?.error_message);
  const statusLabel = failed ? "failed" : item.data?.status ?? "—";

  return (
    <div
      className={[
        "flex h-16 min-w-24 w-fit select-none flex-col justify-between gap-1 rounded-lg border px-2 py-1.5",
        failed
          ? "border-red-300 bg-red-50"
          : "border-darker_foregrund bg-foreground",
        confirmed && !failed ? "border-2 border-green-200" : "",
        subPDFindex === index ? "smallCardShadow" : "",
      ].join(" ")}
      onClick={() => setSubPDFindex(index)}
    >
      <div className="flex items-start justify-between gap-2">
        <h2
          className={`min-w-0 truncate text-xs ${
            failed ? "text-red-700" : "text-text_color/40"
          }`}
        >
          {statusLabel}
        </h2>
        {onDelete && (
          <button
            type="button"
            aria-label={`Delete ${item.name}`}
            className="shrink-0 cursor-pointer rounded p-0.5 text-red-500 transition-colors hover:bg-red-50 hover:text-red-600"
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
          >
            <TrashIcon className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
      <h2
        className={`truncate text-center text-lg leading-none ${
          failed ? "text-red-700" : "text-text_color"
        }`}
      >
        Bill {index}
      </h2>
    </div>
  );
}
