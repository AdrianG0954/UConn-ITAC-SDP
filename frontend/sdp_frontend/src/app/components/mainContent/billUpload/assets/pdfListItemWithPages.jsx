"use client";

export default function PDFListItemWithPages({
  item,
  index,
  setSubPDFindex,
  subPDFindex,
  /** Parse flow: highlight bills the user has opened. Classification: omit; use `item.data.status`. */
  verificationCheck,
}) {
  const openedInParseFlow =
    verificationCheck && verificationCheck[item.PDFName]?.has(item.name);
  const confirmed = item.data?.status === "confirmed";
  const showVerifiedStyle = confirmed || openedInParseFlow;
  const statusLabel = item.data?.status ?? "—";

  return (
    <div
      className={`flex h-12 min-w-20 w-fit select-none flex-col justify-center gap-0.5 rounded-lg border border-darker_foregrund bg-foreground px-1 ${
        showVerifiedStyle ? "border-2 border-green-200" : ""
      } ${subPDFindex === index ? "smallCardShadow" : ""}`}
      onClick={() => setSubPDFindex(index)}
    >
      <h2 className="w-full truncate text-center text-xs text-text_color/40">
        {statusLabel}
      </h2>
      <h2 className="truncate text-center text-lg text-text_color">Bill {index}</h2>
    </div>
  );
}
