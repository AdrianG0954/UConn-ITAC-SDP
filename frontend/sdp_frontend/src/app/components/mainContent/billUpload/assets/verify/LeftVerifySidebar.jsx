"use client";

import {
  ArrowPathIcon,
  DocumentIcon,
  PlusIcon,
  TrashIcon,
} from "@heroicons/react/24/solid";
import CollapsibleSection from "../CollapsibleSection";

function RetryButton({
  disabled,
  pending = false,
  onClick,
  label = "Retry Failed",
  pendingLabel = "Retrying...",
}) {
  if (!onClick) return null;
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={() => {
        if (!disabled) onClick();
      }}
      className={[
        "rounded-full px-3 py-1.5 text-xs font-semibold shadow-sm sm:text-sm",
        disabled
          ? "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50"
          : "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90",
      ].join(" ")}
    >
      {pending ? pendingLabel : label}
    </button>
  );
}

function PdfRow({ name, selected, complete, failed, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        "flex w-full items-center justify-between gap-3 rounded-lg border px-3 py-2 text-left transition-colors",
        failed
          ? "border-red-300 bg-red-50"
          : "border-darker_foregrund bg-foreground",
        complete && !failed ? "border-green-200" : "",
        selected ? "smallCardShadow" : "",
        "hover:bg-white/5",
      ].join(" ")}
    >
      <div className="flex min-w-0 items-center gap-2">
        <DocumentIcon
          className={[
            "h-5 w-5 shrink-0",
            failed ? "text-red-700" : "text-text_color/70",
          ].join(" ")}
        />
        <span
          className={[
            "min-w-0 truncate text-sm font-medium",
            failed ? "text-red-700" : "text-text_color",
          ].join(" ")}
        >
          {name}
        </span>
      </div>
      <span
        className={[
          "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold",
          failed
            ? "bg-red-100 text-red-700"
            : complete
              ? "bg-green-100 text-green-800"
              : "bg-white/5 text-text_color/70",
        ].join(" ")}
      >
        {failed ? "failed" : complete ? "confirmed" : "in progress"}
      </span>
    </button>
  );
}

function BillRow({
  label,
  isAddRow = false,
  selected,
  confirmed,
  failed,
  onClick,
  onRetry,
  retryDisabled,
  onDelete,
  deleteDisabled,
}) {
  const interactive = Boolean(onClick) && !(retryDisabled && deleteDisabled);
  return (
    <div
      onClick={onClick}
      role="button"
      tabIndex={interactive ? 0 : -1}
      onKeyDown={(e) => {
        if (!interactive) return;
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick?.();
        }
      }}
      className={[
        "flex w-full items-center justify-between gap-3 rounded-lg border px-3 py-2 text-left transition-colors",
        isAddRow
          ? "border-dashed border-darker_foregrund bg-foreground/60"
          : failed
            ? "border-red-300 bg-red-50"
            : "border-darker_foregrund bg-foreground",
        confirmed && !failed ? "border-green-200" : "",
        selected ? "smallCardShadow" : "",
        "hover:bg-white/5",
      ].join(" ")}
    >
      <span className="flex min-w-0 items-center gap-2">
        {isAddRow ? (
          <PlusIcon className="h-4 w-4 shrink-0 text-text_color/70" />
        ) : null}
        <span
          className={[
            "min-w-0 truncate text-sm font-medium",
            failed ? "text-red-700" : "text-text_color",
          ].join(" ")}
        >
          {label}
        </span>
      </span>

      {isAddRow ? null : onRetry ? (
        <span className="flex shrink-0 items-center gap-2">
          <span
            className={[
              "rounded-full px-2 py-0.5 text-[11px] font-semibold",
              failed
                ? "bg-red-100 text-red-700"
                : confirmed
                  ? "bg-green-100 text-green-800"
                  : "bg-white/5 text-text_color/70",
            ].join(" ")}
          >
            {failed ? "failed" : confirmed ? "confirmed" : "pending"}
          </span>
          <button
            type="button"
            aria-label="Retry bill"
            disabled={retryDisabled}
            className={[
              "rounded-md p-1",
              retryDisabled
                ? "cursor-not-allowed opacity-40"
                : "cursor-pointer text-text_color/70 hover:bg-white/10 hover:text-text_color",
            ].join(" ")}
            onClick={(e) => {
              e.stopPropagation();
              if (!retryDisabled) onRetry();
            }}
          >
            <ArrowPathIcon className="h-4 w-4" />
          </button>
          {onDelete ? (
            <button
              type="button"
              aria-label="Delete bill"
              disabled={deleteDisabled}
              className={[
                "rounded-md p-1",
                deleteDisabled
                  ? "cursor-not-allowed opacity-40"
                  : "cursor-pointer text-red-400 hover:bg-red-500/10 hover:text-red-300",
              ].join(" ")}
              onClick={(e) => {
                e.stopPropagation();
                if (!deleteDisabled) onDelete();
              }}
            >
              <TrashIcon className="h-4 w-4" />
            </button>
          ) : null}
        </span>
      ) : (
        <span className="flex shrink-0 items-center gap-2">
          <span
            className={[
              "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold",
              failed
                ? "bg-red-100 text-red-700"
                : confirmed
                  ? "bg-green-100 text-green-800"
                  : "bg-white/5 text-text_color/70",
            ].join(" ")}
          >
            {failed ? "failed" : confirmed ? "confirmed" : "pending"}
          </span>
          {onDelete ? (
            <button
              type="button"
              aria-label="Delete bill"
              disabled={deleteDisabled}
              className={[
                "rounded-md p-1",
                deleteDisabled
                  ? "cursor-not-allowed opacity-40"
                  : "cursor-pointer text-red-400 hover:bg-red-500/10 hover:text-red-300",
              ].join(" ")}
              onClick={(e) => {
                e.stopPropagation();
                if (!deleteDisabled) onDelete();
              }}
            >
              <TrashIcon className="h-4 w-4" />
            </button>
          ) : null}
        </span>
      )}
    </div>
  );
}

export default function LeftVerifySidebar({
  pdfTitle = "PDFs",
  billsTitle = "Bills",
  pdfsOpen,
  setPdfsOpen,
  billsOpen,
  setBillsOpen,
  pdfRows,
  selectedPdfIndex,
  onSelectPdfIndex,
  billsRows,
  selectedBillIndex,
  onSelectBillIndex,
  hasPdfFailures,
  hasBillFailures,
  onRetryAllFailedPdfs,
  onRetryAllFailedBills,
  retryPending = false,
  onRetryBill,
  retryBillDisabled = false,
  onAddBill,
  onDeleteBill,
  deleteBillDisabled = false,
  additionalSection = null,
}) {
  return (
    <div className="flex min-h-0 flex-col gap-3">
      <CollapsibleSection
        title={pdfTitle}
        open={pdfsOpen}
        setOpen={setPdfsOpen}
        rightActions={
          hasPdfFailures ? (
            <RetryButton
              disabled={retryPending}
              pending={retryPending}
              onClick={onRetryAllFailedPdfs}
            />
          ) : null
        }
      >
        <div className="flex flex-col gap-2">
          {pdfRows.map((pdf, idx) => (
            <PdfRow
              key={pdf.key ?? idx}
              name={pdf.name}
              selected={idx === selectedPdfIndex}
              complete={Boolean(pdf.complete)}
              failed={Boolean(pdf.failed)}
              onClick={() => onSelectPdfIndex(idx)}
            />
          ))}
        </div>
      </CollapsibleSection>

      <CollapsibleSection
        title={billsTitle}
        open={billsOpen}
        setOpen={setBillsOpen}
        rightActions={
          hasBillFailures ? (
            <RetryButton
              disabled={retryPending}
              pending={retryPending}
              onClick={onRetryAllFailedBills}
            />
          ) : null
        }
      >
        <div className="flex flex-col gap-2">
          {billsRows.length ? (
            billsRows.map((bill, idx) => (
              <BillRow
                key={bill.key ?? idx}
                label={bill.label}
                isAddRow={Boolean(bill.isAddRow)}
                selected={idx === selectedBillIndex}
                confirmed={Boolean(bill.confirmed)}
                failed={Boolean(bill.failed)}
                onClick={() => {
                  if (bill.isAddRow) {
                    onAddBill?.();
                    return;
                  }
                  onSelectBillIndex(idx);
                }}
                onRetry={onRetryBill ? () => onRetryBill(bill, idx) : undefined}
                retryDisabled={
                  retryPending || retryBillDisabled || Boolean(bill.retryDisabled)
                }
                onDelete={
                  bill.isAddRow || !onDeleteBill
                    ? undefined
                    : () => onDeleteBill(bill, idx)
                }
                deleteDisabled={deleteBillDisabled}
              />
            ))
          ) : (
            <p className="text-sm text-text_color/60">No bills yet.</p>
          )}
        </div>
      </CollapsibleSection>

      {additionalSection}
    </div>
  );
}
