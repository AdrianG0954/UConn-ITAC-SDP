"use client";

import { useState } from "react";
import { classificationConfidenceBadgeClass } from "../utils/humanVerifyJobHelpers";

const BILL_TYPES = ["ELECTRICITY", "WATER", "GAS", "FUEL"];

function confidencePercentLabel(confidence) {
  if (typeof confidence !== "number" || !Number.isFinite(confidence)) {
    return null;
  }
  const clamped = Math.min(1, Math.max(0, confidence));
  return `${Math.round(clamped * 100)}%`;
}

/**
 * Edits one bill’s utility type and inclusive page range (1-based in the UI, 0-based in API state).
 * Parent should remount with `key` when pdfindex/subPDFindex changes so local state matches that bill.
 * Page range is pushed to parent only from user input — avoids a loop with parent `pages` array identity.
 */
export default function ClassificationEditForm({
  data,
  pdfindex,
  subPDFindex,
  updateBillTypeName,
  updateSplit,
  maxPage,
}) {
  const [billType, setBillType] = useState(data.bill_type.name);
  const [startPage, setStartPage] = useState(data.pages[0] + 1);
  const [endPage, setEndPage] = useState(data.pages[1] + 1);

  const pageLimit = Math.max(1, Number(maxPage) || 1);

  const pushSplit = (nextStart, nextEnd) => {
    updateSplit(pdfindex, subPDFindex, [nextStart - 1, nextEnd - 1]);
  };

  const clampPage = (value) => {
    if (!Number.isFinite(value)) return 1;
    return Math.min(pageLimit, Math.max(1, value));
  };

  const handleStartPageChange = (value) => {
    const clampedStart = clampPage(value);
    const nextEnd = Math.max(clampedStart, endPage);
    setStartPage(clampedStart);
    setEndPage(nextEnd);
    pushSplit(clampedStart, nextEnd);
  };

  const handleEndPageChange = (value) => {
    const clampedEnd = clampPage(value);
    const nextStart = Math.min(startPage, clampedEnd);
    setStartPage(nextStart);
    setEndPage(clampedEnd);
    pushSplit(nextStart, clampedEnd);
  };

  const confidenceLabel = confidencePercentLabel(data.bill_type?.confidence);

  return (
    <div className="flex w-full flex-col gap-6">
      <section>
        <h3 className="mb-3 text-base font-medium uppercase tracking-wide text-text_color/70">
          Predicted bill type
        </h3>
        <select
          value={billType}
          className="w-full max-w-md rounded-md border-b-2 border-zinc-400 bg-white px-4 py-3 text-base text-black"
          onChange={(e) => {
            const v = e.target.value;
            updateBillTypeName(pdfindex, subPDFindex, v);
            setBillType(v);
          }}
        >
          {BILL_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
        {confidenceLabel ? (
          <p className="mt-2 text-sm text-text_color/80">
            Classification confidence:{" "}
            <span
              className={`inline-block ${classificationConfidenceBadgeClass(data.bill_type?.confidence)}`}
            >
              {confidenceLabel}
            </span>
          </p>
        ) : (
          <p className="mt-2 text-sm text-text_color/60">
            No classification score (manual bill or edited type).
          </p>
        )}
      </section>

      <section>
        <h3 className="mb-3 text-base font-medium uppercase tracking-wide text-text_color/70">
          Page range
        </h3>
        <div className="flex flex-wrap items-end gap-8 rounded-md border-b-2 border-zinc-400 pb-4">
          <label className="flex flex-col gap-2 text-base text-text_color">
            <span>Start page</span>
            <input
              type="number"
              min={1}
              max={Math.max(1, endPage)}
              value={startPage}
              className="w-24 rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black"
              onChange={(e) => {
                handleStartPageChange(Number(e.target.value));
              }}
            />
          </label>
          <label className="flex flex-col gap-2 text-base text-text_color">
            <span>End page</span>
            <input
              type="number"
              min={startPage}
              max={pageLimit}
              value={endPage}
              className="w-24 rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black"
              onChange={(e) => {
                handleEndPageChange(Number(e.target.value));
              }}
            />
          </label>
        </div>
      </section>
    </div>
  );
}
