"use client";

/**
 * Parse-verify modal: PDF + sidebar bill list + `ParsedEditForm`. Local `jsonData` is the source of truth until Update/Confirm PATCHes the API.
 */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { CloseIcon } from "@/svg_icons";
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import LeftVerifySidebar from "../LeftVerifySidebar";
import ParseAdditionalContextSection, {
  withOptionalAdditionalContext,
} from "../ParseAdditionalContextSection";
import ConfirmActionModal from "../ConfirmActionModal";
import { buildPdfIframeSrc } from "../humanVerifyPdfIframeSrc";
import {
  FORM_SCROLL,
  LOAD_BLOCK,
  OVERLAY,
  PANEL,
  LEFT_COLUMN,
  PDF_COLUMN,
  SHELL,
  RIGHT_COLUMN,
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

function billHasParseError(bill) {
  return (
    bill?.error || bill?.status === "failed" || Boolean(bill?.error_message)
  );
}

/** Backend could not load this PDF for parsing (no bill rows yet). */
function pdfHasPrefetchFailure(pdfEntry) {
  if (!pdfEntry?.error) return false;
  return Object.keys(pdfEntry?.bills || {}).length === 0;
}

export default function ParsedHumanVerify({ data, setPopUpView, api }) {
  const [jsonData, setJsonData] = useState(() =>
    normalizeParsedResponsePayload(data),
  );
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);
  const [retryPending, setRetryPending] = useState(false);
  const [confirmPending, setConfirmPending] = useState(false);
  const [pdfsOpen, setPdfsOpen] = useState(true);
  const [billsOpen, setBillsOpen] = useState(true);
  const [contextOpen, setContextOpen] = useState(true);
  const [confirmPromptOpen, setConfirmPromptOpen] = useState(false);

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
  }

  function isPdfComplete(pdfName) {
    const bills = Object.values(jsonData.data?.[pdfName]?.bills || {});
    return (
      bills.length > 0 && bills.every((bill) => bill?.status === "confirmed")
    );
  }

  function hasFailedBills(payload = jsonData) {
    return Object.values(payload?.data || {}).some(
      (pdfEntry) =>
        pdfHasPrefetchFailure(pdfEntry) ||
        Object.values(pdfEntry?.bills || {}).some((bill) =>
          billHasParseError(bill),
        ),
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
      const lastKey = path[path.length - 1];
      if (value === undefined) {
        if (ref && typeof ref === "object") {
          delete ref[lastKey];
        }
      } else {
        ref[lastKey] = value;
      }
      return updated;
    });
  }

  /** Rename a key under `parsed_bill` (path is full path; last segment is the old key). */
  function renameBillKey(pdfindex, subPDFindex, path, newKey) {
    const trimmed = String(newKey ?? "").trim();
    if (!trimmed) return;

    setJsonData((prev) => {
      const updated = structuredClone(prev);
      const pdfID = Object.keys(updated.data)[pdfindex];
      const billID = Object.keys(updated.data[pdfID].bills)[subPDFindex];

      if (path.length === 0) return prev;

      let ref = updated.data[pdfID].bills[billID].parsed_bill;
      const parentPath = path.slice(0, -1);
      const oldKey = path[path.length - 1];

      if (oldKey === trimmed) return prev;

      for (let i = 0; i < parentPath.length; i++) {
        const k = parentPath[i];
        if (ref[k] == null) ref[k] = {};
        ref = ref[k];
      }

      if (ref == null || typeof ref !== "object" || Array.isArray(ref)) {
        return prev;
      }
      if (!(oldKey in ref)) return prev;
      if (trimmed in ref && trimmed !== oldKey) return prev;

      ref[trimmed] = ref[oldKey];
      delete ref[oldKey];
      return updated;
    });
  }

  async function confirmJob(jobId, billId, billData) {
    try {
      setConfirmPending(true);
      if (!billId) {
        console.warn("No bill selected to confirm");
        return;
      }

      await api.patch(`/jobs/${jobId}/bills/${billId}`, {
        bill_status: "confirmed",
        parsed_bill: billData?.parsed_bill || {},
      });

      const confirmedBillIds = new Set([String(billId)]);
      let nextState = null;
      setJsonData((prev) => {
        const updated = structuredClone(prev);
        for (const pdfEntry of Object.values(updated.data || {})) {
          for (const [billId, billData] of Object.entries(
            pdfEntry?.bills || {},
          )) {
            if (confirmedBillIds.has(String(billId))) {
              billData.status = "confirmed";
            }
          }
        }
        nextState = updated;
        return updated;
      });

      const allConfirmed =
        nextState &&
        Object.values(nextState.data || {}).length > 0 &&
        Object.values(nextState.data || {}).every((pdfEntry) => {
          const bills = Object.values(pdfEntry?.bills || {});
          return (
            bills.length > 0 && bills.every((b) => b?.status === "confirmed")
          );
        });

      if (allConfirmed) {
        // Close the verify modal so the job list/next UI isn't stuck behind it.
        setPopUpView("");
      }

      alert(allConfirmed ? "All bills confirmed." : "Bill confirmed.");
    } catch (error) {
      console.error("Failed to confirm bills:", error);
      alert("Failed to confirm bills, check console for details.");
    } finally {
      setConfirmPending(false);
    }
  }

  async function updateBill(jobId, billId, billData) {
    try {
      setConfirmPending(true);
      if (!billId) {
        console.warn("No bill selected to update");
        return;
      }
      await api.patch(`/jobs/${jobId}/bills/${billId}`, {
        parsed_bill: billData?.parsed_bill || {},
      });
      alert("Bill updated.");
    } catch (error) {
      console.error("Failed to update bill:", error);
      alert("Failed to update bill, check console for details.");
    } finally {
      setConfirmPending(false);
    }
  }

  function mergePartialParseRetry(nextParsedData) {
    setJsonData((prev) => {
      const normalized = normalizeParsedResponsePayload(nextParsedData);
      const updated = structuredClone(prev);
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
      const jobId = jsonData.job_id;
      const enriched = parseBody.map((item) =>
        withOptionalAdditionalContext(jobId, item.image_id, {
          image_id: item.image_id,
          bill_ids: item.bill_ids,
        }),
      );
      const retried = await api.post(`/jobs/${jobId}/parse`, enriched, {
        "Idempotency-Key": buildIdempotencyKey(),
      });
      mergePartialParseRetry(retried);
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
  const currentPdfPrefetchFailed = pdfHasPrefetchFailure(currentPdf);
  const currentPdfHasFailedBills = Object.values(currentPdf?.bills || {}).some(
    (bill) => billHasParseError(bill),
  );
  const canConfirmParsedBills =
    hasSelectedBill && hasAnyBills() && !currentBillConfirmed;
  const allPdfsConfirmed =
    pdfKeys.length > 0 && pdfKeys.every((pdfId) => isPdfComplete(pdfId));

  return (
    <HumanVerifyModalPortal>
      <div className={OVERLAY}>
        <div className={SHELL}>
          <aside className={LEFT_COLUMN}>
            <section
              className={`${PANEL} flex min-h-0 flex-1 flex-col overflow-hidden`}
            >
              <h2 className={`${TITLE_PDFS} mb-3`}>PDFs & Bills</h2>
              <div className="min-h-0 flex-1 overflow-y-auto pr-1">
                <LeftVerifySidebar
                  pdfsOpen={pdfsOpen}
                  setPdfsOpen={setPdfsOpen}
                  billsOpen={billsOpen}
                  setBillsOpen={setBillsOpen}
                  pdfRows={pdfKeys.map((pdfId, index) => ({
                    key: pdfId,
                    name: jsonData.data[pdfId].pdfName ?? `PDF ${index + 1}`,
                    complete: isPdfComplete(pdfId),
                    failed:
                      pdfHasFailedBills(pdfId) ||
                      pdfHasPrefetchFailure(jsonData.data[pdfId]),
                  }))}
                  selectedPdfIndex={pdfIndex}
                  onSelectPdfIndex={(idx) => handlePdfIndexChange(idx)}
                  billsRows={Object.entries(
                    Object.values(jsonData.data || {})[pdfIndex]?.bills || {},
                  ).map(([billId, billData], index) => ({
                    key: billId,
                    label: `Bill ${index + 1}`,
                    statusLabel: billHasParseError(billData)
                      ? "failed"
                      : (billData?.status ?? "—"),
                    confirmed: billData?.status === "confirmed",
                    failed: billHasParseError(billData),
                    billId,
                  }))}
                  selectedBillIndex={billIndex}
                  onSelectBillIndex={(idx) => setBillIndex(idx)}
                  hasPdfFailures={failedBillsPresent}
                  hasBillFailures={currentPdfHasFailedBills}
                  onRetryAllFailedPdfs={() => {
                    if (!retryPending) retryAllFailedBills();
                  }}
                  onRetryAllFailedBills={() => {
                    if (!retryPending) retryFailedBillsForCurrentPdf();
                  }}
                  retryPending={retryPending}
                  onRetryBill={(bill) => {
                    if (!currentPdfId) return;
                    const targetBillId = bill?.billId;
                    if (!targetBillId) return;
                    retryBills([
                      { image_id: currentPdfId, bill_ids: [targetBillId] },
                    ]);
                  }}
                  additionalSection={
                    currentPdfId ? (
                      <ParseAdditionalContextSection
                        key={`${jsonData.job_id}:${currentPdfId}`}
                        jobId={jsonData.job_id}
                        imageId={currentPdfId}
                        enabled={true}
                        open={contextOpen}
                        setOpen={setContextOpen}
                      />
                    ) : null
                  }
                />
              </div>
            </section>
          </aside>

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

          <aside className={RIGHT_COLUMN}>
            <section
              className={`flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden ${PANEL}`}
            >
              <div className={VERIFY_HEADER}>
                <h2 className={VERIFY_TITLE}>Human verification</h2>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    aria-label="Close"
                    title={
                      retryPending
                        ? "Wait for parse retry to finish"
                        : undefined
                    }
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

              <div className={FORM_SCROLL}>
                {currentPdfPrefetchFailed ? (
                  <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
                    <p className="font-semibold">
                      Could not start parsing this PDF
                    </p>
                    <p className="mt-2 whitespace-pre-wrap">
                      {currentPdf?.error_message ||
                        "Something went wrong before bills could be loaded."}
                    </p>
                  </div>
                ) : currentBill ? (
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
                      renameKey={(path, newKey) =>
                        renameBillKey(pdfIndex, billIndex, path, newKey)
                      }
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

              {!currentPdfPrefetchFailed ? (
                <div className="mt-3 flex shrink-0 flex-col gap-2">
                  {currentBillHasError ? (
                    <button
                      type="button"
                      disabled={!currentBillId || retryPending}
                      onClick={() => {
                        retryCurrentBill();
                      }}
                      className={[
                        "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                        currentBillId && !retryPending
                          ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                          : "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50",
                      ].join(" ")}
                    >
                      {retryPending ? "Retrying..." : "Retry"}
                    </button>
                  ) : (
                    <>
                      <button
                        type="button"
                        disabled={
                          !currentBillId ||
                          currentBillConfirmed ||
                          confirmPending
                        }
                        onClick={() => {
                          if (!currentBillId || currentBillConfirmed) return;
                          updateBill(
                            jsonData.job_id,
                            currentBillId,
                            currentBillData,
                          );
                        }}
                        className={[
                          "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                          currentBillId &&
                          !currentBillConfirmed &&
                          !confirmPending
                            ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                            : "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50",
                        ].join(" ")}
                      >
                        {confirmPending ? "Saving..." : "Update"}
                      </button>
                      <button
                        type="button"
                        disabled={!canConfirmParsedBills || confirmPending}
                        onClick={() => {
                          if (!canConfirmParsedBills) return;
                          setConfirmPromptOpen(true);
                        }}
                        className={[
                          "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                          canConfirmParsedBills && !confirmPending
                            ? "cursor-pointer bg-background text-black hover:opacity-90"
                            : "cursor-not-allowed bg-background/50 text-black/50",
                        ].join(" ")}
                      >
                        {currentBillConfirmed ? "Confirmed" : "Confirm"}
                      </button>
                    </>
                  )}
                </div>
              ) : null}
            </section>
          </aside>
        </div>
      </div>

      <ConfirmActionModal
        open={confirmPromptOpen}
        busy={confirmPending || retryPending}
        onCancel={() => setConfirmPromptOpen(false)}
        onConfirm={() => {
          if (!canConfirmParsedBills) return;
          setConfirmPromptOpen(false);
          confirmJob(jsonData.job_id, currentBillId, currentBillData);
        }}
      />
    </HumanVerifyModalPortal>
  );
}
