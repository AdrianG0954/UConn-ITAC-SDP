"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { CloseIcon } from "@/svg_icons";
import PDFListItem from "../pdfListItem";
import PDFListItemWithPages from "../pdfListItemWithPages";
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import { buildPdfIframeSrc } from "../humanVerifyPdfIframeSrc";
import {
  CONFIRM_BTN,
  FORM_SCROLL,
  LOAD_BLOCK,
  OVERLAY,
  PANEL,
  PDF_COLUMN,
  SHELL,
  SIDE_COLUMN,
  STRIP_BILLS,
  STRIP_PDFS,
  TITLE_BILLS,
  TITLE_PDFS,
  VERIFY_HEADER,
  VERIFY_TITLE,
} from "../humanVerifyModalTokens";
import ParsedEditForm from "./parsedEditForm";
import {
  cloneJobPayload,
  normalizeParsedResponsePayload,
} from "../humanVerifyJobHelpers";
import {
  fetchParsedPdfRow,
  revokeBlobUrlsInHumanVerifyPayload,
} from "../humanVerifyPdfAttachment";

function buildIdempotencyKey() {
  return (
    globalThis.crypto?.randomUUID?.() ??
    `${Date.now()}-${Math.random().toString(36).slice(2)}`
  );
}

// Treat any explicit parse error signal as a failed bill in the review UI.
function billHasParseError(bill) {
  return bill?.error || bill?.status === "failed" || Boolean(bill?.error_message);
}

/**
 * Post-parse human verification. Same shell as classification; `jsonData` is source of truth.
 */
export default function ParsedHumanVerify({ data, setPopUpView, api }) {
  const [jsonData, setJsonData] = useState(() =>
    normalizeParsedResponsePayload(data),
  );
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);
  const [retryPending, setRetryPending] = useState(false);
  const [confirmPending, setConfirmPending] = useState(false);

  const jsonDataRef = useRef(jsonData);
  jsonDataRef.current = jsonData;

  useLayoutEffect(() => {
    setJsonData((prev) => {
      revokeBlobUrlsInHumanVerifyPayload(prev);
      return normalizeParsedResponsePayload(cloneJobPayload(data));
    });
  }, [data]);

  useEffect(() => {
    let cancelled = false;
    const urlsCreatedHere = [];

    async function attachAllPdfBlobs() {
      const normalized = normalizeParsedResponsePayload(cloneJobPayload(data));
      const next = { ...normalized, data: { ...normalized.data } };
      for (const [imageId, entry] of Object.entries(next.data)) {
        try {
          const { row, blobUrl } = await fetchParsedPdfRow(api, imageId, entry);
          if (cancelled) {
            URL.revokeObjectURL(blobUrl);
            return;
          }
          urlsCreatedHere.push(blobUrl);
          next.data[imageId] = row;
        } catch (e) {
          console.error("Failed to load PDF:", e);
          next.data[imageId] = entry;
        }
      }
      if (cancelled) {
        urlsCreatedHere.forEach((u) => URL.revokeObjectURL(u));
        return;
      }
      setJsonData(next);
    }

    attachAllPdfBlobs();

    return () => {
      cancelled = true;
      urlsCreatedHere.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [data, api]);

  useEffect(() => {
    return () => {
      revokeBlobUrlsInHumanVerifyPayload(jsonDataRef.current);
    };
  }, []);

  function handlePdfIndexChange(nextIndex) {
    setPdfIndex(nextIndex);
    setBillIndex(null);
  }

  function isPdfComplete(pdfName) {
    const bills = Object.values(jsonData.data?.[pdfName]?.bills || {});
    return bills.length > 0 && bills.every((bill) => bill?.status === "confirmed");
  }

  function hasFailedBills(payload = jsonData) {
    return Object.values(payload?.data || {}).some((pdfEntry) =>
      Object.values(pdfEntry?.bills || {}).some((bill) => billHasParseError(bill)),
    );
  }

  function pdfHasFailedBills(pdfName) {
    return Object.values(jsonData.data?.[pdfName]?.bills || {}).some((bill) =>
      billHasParseError(bill),
    );
  }

  function hasAnyBills(payload = jsonData) {
    return Object.values(payload?.data || {}).some(
      (pdfEntry) => Object.keys(pdfEntry?.bills || {}).length > 0,
    );
  }

  function updateBillField(pdfindex, subPDFindex, path, value) {
    setJsonData((prev) => {
      const updated = structuredClone(prev);
      const pdfID = Object.keys(updated.data)[pdfindex];
      const billID = Object.keys(updated.data[pdfID].bills)[subPDFindex];

      if (path.length === 0) {
        updated.data[pdfID].bills[billID].parsed_bill = value;
        return updated;
      }

      let ref = updated.data[pdfID].bills[billID].parsed_bill;
      for (let i = 0; i < path.length - 1; i++) {
        if (ref[path[i]] == null) ref[path[i]] = {};
        ref = ref[path[i]];
      }
      ref[path[path.length - 1]] = value;
      return updated;
    });
  }

  async function confirmJob(jobId, billId, billData) {
    try {
      setConfirmPending(true);
      const billsToConfirm = [
        {
          bill_id: billId,
          parsed_bill: billData?.parsed_bill || {},
        },
      ];
      if (billsToConfirm.length === 0) {
        console.warn("No bills to confirm");
        return;
      }
      await api.patch(`/jobs/${jobId}/bills/confirm-parse`, billsToConfirm, {
        headers: { "Content-Type": "application/json" },
      });
      const confirmedBillIds = new Set(
        billsToConfirm.map((bill) => String(bill.bill_id)),
      );
      setJsonData((prev) => {
        const updated = structuredClone(prev);
        for (const pdfEntry of Object.values(updated.data || {})) {
          for (const [billId, billData] of Object.entries(pdfEntry?.bills || {})) {
            if (confirmedBillIds.has(String(billId))) {
              billData.status = "confirmed";
            }
          }
        }
        return updated;
      });
      alert("Bills confirmed successfully!");
    } catch (error) {
      console.error("Failed to confirm bills:", error);
      alert("Failed to confirm bills, check console for details.");
    } finally {
      setConfirmPending(false);
    }
  }

  function mergeRetryResponse(nextParsedData) {
    setJsonData((prev) => {
      const normalized = normalizeParsedResponsePayload(nextParsedData);
      const updated = structuredClone(prev);
      // The retry endpoint returns only the retried bills, so merge them into the
      // existing PDF/bill tree instead of replacing the whole review payload.
      for (const [imageId, pdfData] of Object.entries(normalized?.data || {})) {
        if (!updated.data[imageId]) {
          updated.data[imageId] = pdfData;
          continue;
        }

        updated.data[imageId] = {
          ...updated.data[imageId],
          ...pdfData,
          bills: {
            ...(updated.data[imageId].bills || {}),
            ...(pdfData.bills || {}),
          },
        };
      }
      return updated;
    });
  }

  async function retryBills(parseBody) {
    if (!parseBody.length) return;

    try {
      setRetryPending(true);
      const retried = await api.post(`/jobs/${jsonData.job_id}/parse`, parseBody, {
        "Idempotency-Key": buildIdempotencyKey(),
      });
      mergeRetryResponse(retried);
    } catch (error) {
      console.error("Failed to retry bill parsing:", error);
      alert("Failed to retry bill parsing, check console for details.");
    } finally {
      setRetryPending(false);
    }
  }

  const pdfEntries = jsonData.data || {};
  const pdfKeys = Object.keys(pdfEntries);
  const currentPdfId = pdfKeys[pdfIndex];
  const currentPdf = pdfKeys[pdfIndex] ? pdfEntries[pdfKeys[pdfIndex]] : {};
  const billEntries = Object.entries(currentPdf.bills || {});
  const currentBill = billIndex != null ? billEntries[billIndex] : null;
  const currentBillId = currentBill?.[0] ?? null;
  const currentBillData = currentBill?.[1] ?? null;
  const currentBillHasError = billHasParseError(currentBillData);
  const currentBillConfirmed = currentBillData?.status === "confirmed";
  const hasSelectedBill = currentBillId != null;

  async function retryCurrentBill() {
    if (!currentPdfId || !currentBillId) return;
    await retryBills([{ image_id: currentPdfId, bill_ids: [currentBillId] }]);
  }

  async function retryAllFailedBills() {
    // Group only failed bills by PDF/image so the backend can re-run parse on
    // just the subset that needs another attempt.
    const parseBody = Object.entries(pdfEntries)
      .map(([imageId, pdfData]) => {
        const bill_ids = Object.entries(pdfData?.bills || {})
          .filter(([, bill]) => billHasParseError(bill))
          .map(([billId]) => billId);

        if (bill_ids.length === 0) return null;
        return { image_id: imageId, bill_ids };
      })
      .filter(Boolean);

    await retryBills(parseBody);
  }

  async function retryFailedBillsForCurrentPdf() {
    if (!currentPdfId) return;

    const bill_ids = Object.entries(currentPdf?.bills || {})
      .filter(([, bill]) => billHasParseError(bill))
      .map(([billId]) => billId);

    if (!bill_ids.length) return;
    await retryBills([{ image_id: currentPdfId, bill_ids }]);
  }

  const pdfIframeSrc = buildPdfIframeSrc(
    currentPdf.pdfImage,
    currentBillData?.page_splits?.[0],
  );
  const pdfIframeKey = `${pdfKeys[pdfIndex] ?? "pdf"}-${currentBillId ?? "overview"}-${currentBillData?.page_splits?.[0] ?? 0}`;

  const failedBillsPresent = hasFailedBills();
  const currentPdfHasFailedBills = Object.values(currentPdf?.bills || {}).some((bill) =>
    billHasParseError(bill),
  );
  const canConfirmParsedBills =
    hasSelectedBill && hasAnyBills() && !currentBillConfirmed;

  return (
    <HumanVerifyModalPortal>
      <div className={OVERLAY}>
        <div className={SHELL}>
          <section className={`${PDF_COLUMN} ${PANEL}`}>
            {pdfIframeSrc ? (
              <iframe
                key={pdfIframeKey}
                title="Parsed bill PDF preview"
                src={pdfIframeSrc}
                className="h-full min-h-0 w-full flex-1 rounded-xl bg-zinc-900/80"
              />
            ) : (
              <div className={LOAD_BLOCK}>Loading PDF…</div>
            )}
          </section>

          <aside className={SIDE_COLUMN}>
            <section className={`shrink-0 ${PANEL}`}>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h2 className={`${TITLE_PDFS} mb-0`}>PDFs</h2>
                <div className="flex shrink-0 flex-wrap items-center justify-end gap-2 sm:gap-3">
                  {failedBillsPresent ? (
                    <button
                      type="button"
                      disabled={retryPending}
                      onClick={() => {
                        if (!retryPending) retryAllFailedBills();
                      }}
                      className={`${CONFIRM_BTN} px-4 py-1.5 text-sm ${
                        retryPending
                          ? "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50"
                          : "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                      }`}
                    >
                      {retryPending ? "Retrying..." : "Retry All Failed"}
                    </button>
                  ) : null}
                  <button
                    type="button"
                    aria-label="Close"
                    title={retryPending ? "Wait for parse retry to finish" : undefined}
                    disabled={retryPending}
                    onClick={() => setPopUpView("")}
                    className={`shrink-0 rounded-full p-1.5 sm:p-2 ${
                      retryPending
                        ? "cursor-not-allowed opacity-40"
                        : "hover:bg-white/10"
                    }`}
                  >
                    <CloseIcon
                      color="#FFFFFF"
                      className="h-8 w-8 fill-white sm:h-9 sm:w-9"
                    />
                  </button>
                </div>
              </div>
              <div className={STRIP_PDFS}>
                {pdfKeys.map((pdfId, index) => (
                  <div key={pdfId} className="shrink-0">
                    <PDFListItem
                      item={{
                        name:
                          jsonData.data[pdfId].pdfName ?? `PDF ${index + 1}`,
                      }}
                      index={index}
                      pdfindex={pdfIndex}
                      setPDFindex={handlePdfIndexChange}
                      isComplete={isPdfComplete(pdfId)}
                      hasError={pdfHasFailedBills(pdfId)}
                    />
                  </div>
                ))}
              </div>
            </section>

            <section className={`shrink-0 ${PANEL}`}>
              <div className="mb-2 flex items-center justify-between gap-3">
                <h2 className={TITLE_BILLS}>Bills</h2>
                {currentPdfHasFailedBills ? (
                  <button
                    type="button"
                    disabled={retryPending}
                    onClick={() => {
                      if (!retryPending) {
                        retryFailedBillsForCurrentPdf();
                      }
                    }}
                    className={`${CONFIRM_BTN} px-4 py-1.5 text-sm ${
                      retryPending
                        ? "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50"
                        : "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                    }`}
                  >
                    {retryPending ? "Retrying..." : "Retry All Failed"}
                  </button>
                ) : null}
              </div>
              <div className={STRIP_BILLS}>
                {Object.entries(
                  Object.values(jsonData.data || {})[pdfIndex]?.bills || {},
                ).map(([billName, billData], index) => {
                  const pdfName = pdfKeys[pdfIndex];
                  return (
                    <div key={billName} className="shrink-0">
                      <PDFListItemWithPages
                        item={{
                          name: billName,
                          data: billData,
                          PDFName: pdfName,
                        }}
                        index={index}
                        subPDFindex={billIndex}
                        setSubPDFindex={(i) => {
                          setBillIndex(i);
                        }}
                      />
                    </div>
                  );
                })}
              </div>
            </section>

            <section
              className={`flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden ${PANEL}`}
            >
              <div className={VERIFY_HEADER}>
                <h2 className={VERIFY_TITLE}>Human verification</h2>
                <button
                  type="button"
                  disabled={
                    currentBillHasError
                      ? !currentBillId || retryPending
                      : !canConfirmParsedBills || confirmPending
                  }
                  onClick={() => {
                    if (currentBillHasError) {
                      retryCurrentBill();
                      return;
                    }
                    if (canConfirmParsedBills) {
                      confirmJob(jsonData.job_id, currentBillId, currentBillData);
                    }
                  }}
                  className={`${CONFIRM_BTN} ${
                    (currentBillHasError && currentBillId && !retryPending) ||
                    (!currentBillHasError && canConfirmParsedBills && !confirmPending)
                      ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                      : "cursor-not-allowed opacity-50"
                  }`}
                >
                  {currentBillHasError
                    ? retryPending
                      ? "Retrying..."
                      : "Retry"
                    : confirmPending
                      ? "Confirming..."
                      : "Confirm"}
                </button>
              </div>

              <div className={FORM_SCROLL}>
                {currentBill ? (
                  <>
                    {currentBillHasError && (
                      <div className="mb-4 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
                        {currentBillData?.error_message ||
                          "This bill failed to parse. Retry it to continue."}
                      </div>
                    )}
                    <ParsedEditForm
                      subPDFindex={billIndex}
                      pdfindex={pdfIndex}
                      updateField={updateBillField}
                      name={currentBill[0]}
                      data={currentBill[1]}
                      json_data={jsonData}
                    />
                  </>
                ) : (
                  <p className="text-base text-text_color/60">
                    Select a bill above to edit parsed fields.
                  </p>
                )}
              </div>
            </section>
          </aside>
        </div>
      </div>
    </HumanVerifyModalPortal>
  );
}
