"use client";

/**
 * Parse-verify modal: PDF + sidebar bill list + `ParsedEditForm`. Local `jsonData` is the source of truth until Update/Confirm PATCHes the API.
 */

import {
  useEffect,
  useLayoutEffect,
  useReducer,
  useRef,
  useState,
} from "react";
import { CloseIcon } from "@/svg_icons";
import HumanVerifyModalPortal from "../modals/HumanVerifyModalPortal";
import HumanVerifyThreeColumnLayout from "../verify/HumanVerifyThreeColumnLayout";
import LeftVerifySidebar from "../verify/LeftVerifySidebar";
import ParseAdditionalContextSection, {
  ensureParseAdditionalContextBaseline,
  parseAdditionalContextChangedSinceLastParse,
  recordParseRequestContextSnapshots,
  withOptionalAdditionalContext,
} from "../ParseAdditionalContextSection";
import ConfirmActionModal from "../modals/ConfirmActionModal";
import { buildPdfIframeSrc } from "../utils/humanVerifyPdfIframeSrc";
import {
  FORM_SCROLL,
  LOAD_BLOCK,
  TITLE_PDFS,
  VERIFY_HEADER,
  VERIFY_TITLE,
} from "../utils/humanVerifyModalTokens";
import ParsedEditForm from "./parsedEditForm";
import AnalysisModal from "./analysisModal";
import {
  cloneJobPayload,
  billHasParseError,
  enrichJobPayloadWithParsedBillValidation,
  mergeParseResponseIntoJobState,
  normalizeParsedResponsePayload,
  parsedBillRecordFromApiGet,
} from "../utils/humanVerifyJobHelpers";
import {
  fetchParsedPdfRow,
  revokeBlobUrlsInHumanVerifyPayload,
} from "../utils/humanVerifyPdfAttachment";

function buildIdempotencyKey() {
  return (
    globalThis.crypto?.randomUUID?.() ??
    `${Date.now()}-${Math.random().toString(36).slice(2)}`
  );
}

/** Backend could not load this PDF for parsing (no bill rows yet). */
function pdfHasPrefetchFailure(pdfEntry) {
  if (!pdfEntry?.error) return false;
  return Object.keys(pdfEntry?.bills || {}).length === 0;
}

function canRetryParseForBill(jobId, imageId, bill) {
  if (!bill) return false;
  if (billHasParseError(bill)) return true;
  return parseAdditionalContextChangedSinceLastParse(jobId, imageId);
}

/**
 * Post-parse human verification. Same shell as classification; `jsonData` is source of truth.
 */
export default function ParsedHumanVerify({
  data,
  setPopUpView,
  api,
  openAnalysisOnLoad = false,
  analysisFromStoredOnly = false,
}) {
  const [jsonData, setJsonData] = useState(() =>
    normalizeParsedResponsePayload(data),
  );
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);
  const [retryPending, setRetryPending] = useState(false);
  const [confirmPending, setConfirmPending] = useState(false);
  const [analysisPending, setAnalysisPending] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [analysisError, setAnalysisError] = useState("");
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [pdfsOpen, setPdfsOpen] = useState(true);
  const [billsOpen, setBillsOpen] = useState(true);
  const [contextOpen, setContextOpen] = useState(true);
  const [confirmPromptOpen, setConfirmPromptOpen] = useState(false);
  /** Re-render when “Additional context” text changes so retry affordances update. */
  const [, bumpParseContextFromEditor] = useReducer((n) => n + 1, 0);

  const jsonDataRef = useRef(jsonData);
  jsonDataRef.current = jsonData;

  useLayoutEffect(() => {
    const normalized = normalizeParsedResponsePayload(cloneJobPayload(data));
    setJsonData((prev) => {
      revokeBlobUrlsInHumanVerifyPayload(prev);
      return normalized;
    });
    const jobId = normalized.job_id;
    for (const imageId of Object.keys(normalized.data || {})) {
      ensureParseAdditionalContextBaseline(jobId, imageId);
    }
    setAnalysisOpen(false);
    setAnalysisData(null);
    setAnalysisError("");
    setPdfIndex(0);
    setBillIndex(null);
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
      const enriched = await enrichJobPayloadWithParsedBillValidation(api, next, {
        skipIfHasValidation: true,
      });
      if (cancelled) {
        return;
      }
      setJsonData(enriched);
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
    if (retryPending) return;
    setPdfIndex(nextIndex);
    setBillIndex(0);
  }

  function isPdfComplete(pdfName) {
    const bills = Object.values(jsonData.data?.[pdfName]?.bills || {});
    return bills.length > 0 && bills.every((bill) => bill?.status === "confirmed");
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
      const fresh = parsedBillRecordFromApiGet(await api.get(`/bill/${billId}`));
      setJsonData((prev) => {
        const updated = structuredClone(prev);
        for (const pdfEntry of Object.values(updated.data || {})) {
          const bills = pdfEntry?.bills;
          if (bills && Object.prototype.hasOwnProperty.call(bills, billId)) {
            bills[billId] = {
              ...bills[billId],
              parsed_bill: fresh.parsed_bill,
              parsed_bill_validation: fresh.parsed_bill_validation,
              page_splits: fresh.page_splits,
            };
            break;
          }
        }
        return updated;
      });
      alert("Bill updated.");
    } catch (error) {
      console.error("Failed to update bill:", error);
      alert("Failed to update bill, check console for details.");
    } finally {
      setConfirmPending(false);
    }
  }

  async function retryBills(parseBody) {
    if (!parseBody.length) return;

    const jobId = jsonDataRef.current.job_id;
    const payload = jsonDataRef.current;
    const filtered = parseBody
      .map((item) => {
        const pdf = payload?.data?.[item.image_id];
        const bill_ids = (item.bill_ids || []).filter((billId) =>
          canRetryParseForBill(jobId, item.image_id, pdf?.bills?.[billId]),
        );
        if (!bill_ids.length) return null;
        return { ...item, bill_ids };
      })
      .filter(Boolean);

    if (!filtered.length) {
      alert(
        "Parse retry is only available for failed bills, or after you change additional context for that PDF.",
      );
      return;
    }

    try {
      setRetryPending(true);
      const enrichedBody = filtered.map((item) =>
        withOptionalAdditionalContext(jobId, item.image_id, {
          image_id: item.image_id,
          bill_ids: item.bill_ids,
        }),
      );
      const retried = await api.post(`/jobs/${jobId}/parse`, enrichedBody, {
        "Idempotency-Key": buildIdempotencyKey(),
      });
      const normalized = normalizeParsedResponsePayload(retried);
      const withValidation = await enrichJobPayloadWithParsedBillValidation(
        api,
        normalized,
        { skipIfHasValidation: false },
      );
      setJsonData((prev) => mergeParseResponseIntoJobState(prev, withValidation));
      recordParseRequestContextSnapshots(jobId, enrichedBody);
    } catch (error) {
      console.error("Failed to retry bill parsing:", error);
      alert("Failed to retry bill parsing, check console for details.");
    } finally {
      setRetryPending(false);
    }
  }

  const pdfEntries = jsonData.data || {};
  const pdfKeys = Object.keys(pdfEntries);
  const visiblePdfKeys = pdfKeys;
  const currentPdfId = visiblePdfKeys[pdfIndex];
  const currentPdf = currentPdfId ? pdfEntries[currentPdfId] : {};
  const billEntries = Object.entries(currentPdf?.bills || {});
  const currentBill = billIndex != null ? billEntries[billIndex] : null;
  const currentBillId = currentBill?.[0] ?? null;
  const currentBillData = currentBill?.[1] ?? null;
  const currentBillHasError = billHasParseError(currentBillData);
  const currentBillConfirmed = currentBillData?.status === "confirmed";
  const hasSelectedBill = currentBillId != null;

  /** Index of the selected bill in the full `bills` map — required for `updateBillField` / `renameBillKey`. */
  const billSubIndexForApi =
    currentPdfId && currentBillId != null
      ? Object.keys(pdfEntries[currentPdfId]?.bills || {}).indexOf(
          String(currentBillId),
        )
      : -1;

  const pdfIndexForApi =
    currentPdfId != null ? pdfKeys.indexOf(currentPdfId) : -1;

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
  const pdfIframeKey = `${currentPdfId ?? "pdf"}-${currentBillId ?? "overview"}-${currentBillData?.page_splits?.[0] ?? 0}`;

  const failedBillsPresent = hasFailedBills();
  const currentPdfPrefetchFailed = pdfHasPrefetchFailure(currentPdf);
  const currentPdfHasFailedBills = Object.values(currentPdf?.bills || {}).some(
    (bill) => billHasParseError(bill),
  );
  const canConfirmParsedBills =
    hasSelectedBill && hasAnyBills() && !currentBillConfirmed;

  /** Match classification footer: Update/Confirm always visible; disabled when bill failed to parse. */
  const canUpdateSelectedParsedBill =
    Boolean(currentBillId) &&
    !currentBillConfirmed &&
    !confirmPending &&
    !retryPending &&
    !currentBillHasError;

  const canConfirmSelectedParsedBill =
    canConfirmParsedBills &&
    !confirmPending &&
    !retryPending &&
    !currentBillHasError;

  const reviewableBills = Object.entries(pdfEntries).flatMap(([, pdfEntry]) =>
    Object.entries(pdfEntry?.bills || {}).filter(
      ([, bill]) => !billHasParseError(bill),
    ),
  );
  const allReviewableBillsConfirmed =
    reviewableBills.length > 0 &&
    reviewableBills.every(([, bill]) => bill?.status === "confirmed");
  const analysisDisabled =
    analysisPending ||
    confirmPending ||
    !allReviewableBillsConfirmed ||
    failedBillsPresent;

  useEffect(() => {
    if (pdfIndex >= visiblePdfKeys.length) {
      setPdfIndex(0);
      setBillIndex(null);
    }
  }, [pdfIndex, visiblePdfKeys.length]);

  useEffect(() => {
    if (billIndex != null && billIndex >= billEntries.length) {
      setBillIndex(billEntries.length > 0 ? 0 : null);
    }
  }, [billEntries.length, billIndex]);

  // Auto-select first bill when opening the modal / switching PDFs.
  useEffect(() => {
    if (retryPending) return;
    if (billIndex == null && billEntries.length > 0) {
      setBillIndex(0);
    }
  }, [billEntries.length, billIndex, retryPending]);

  async function openAnalysisModal() {
    try {
      setAnalysisPending(true);
      setAnalysisError("");
      setAnalysisOpen(true);
      const storedAnalysisResponse = await api.get(`/jobs/${jsonData.job_id}/analysis`);
      const storedAnalysisData = storedAnalysisResponse?.data || {};

      if (Object.keys(storedAnalysisData).length > 0) {
        setAnalysisData(storedAnalysisData);
        return;
      }

      if (analysisFromStoredOnly) {
        setAnalysisData(null);
        setAnalysisError("No saved analysis found for this job yet.");
        return;
      }

      const filterPayload = await api.post(
        `/jobs/${jsonData.job_id}/bills/filter`,
      );
      // ApiClient returns the JSON body as-is; this endpoint is a UUID[], not { data: ... }.
      const billIdsForAnalysis = Array.isArray(filterPayload)
        ? filterPayload
        : Array.isArray(filterPayload?.data)
          ? filterPayload.data
          : [];
      if (billIdsForAnalysis.length === 0) {
        setAnalysisData(null);
        setAnalysisError("No bills are available for analysis in this job.");
        return;
      }

      const runResponse = await api.post(
        `/jobs/${jsonData.job_id}/analysis/run`,
        billIdsForAnalysis,
      );
      setAnalysisData(runResponse?.data || {});
    } catch (error) {
      console.error("Failed to run analysis:", error);
      setAnalysisData(null);
      setAnalysisError("Failed to run analysis. Check console for details.");
    } finally {
      setAnalysisPending(false);
    }
  }

  useEffect(() => {
    if (!openAnalysisOnLoad) {
      return;
    }
    openAnalysisModal();
    // Run once when loaded for analyzed job resume flow.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openAnalysisOnLoad]);

  return (
    <HumanVerifyModalPortal>
      <HumanVerifyThreeColumnLayout
        sidebar={
          <>
              <h2 className={`${TITLE_PDFS} mb-3`}>PDFs & Bills</h2>
              <div className="min-h-0 flex-1 overflow-y-auto pr-1">
                <LeftVerifySidebar
                  pdfsOpen={pdfsOpen}
                  setPdfsOpen={setPdfsOpen}
                  billsOpen={billsOpen}
                  setBillsOpen={setBillsOpen}
                  pdfRows={visiblePdfKeys.map((pdfId, index) => ({
                    key: pdfId,
                    name: jsonData.data[pdfId].pdfName ?? `PDF ${index + 1}`,
                    complete: isPdfComplete(pdfId),
                    failed:
                      pdfHasFailedBills(pdfId) ||
                      pdfHasPrefetchFailure(jsonData.data[pdfId]),
                  }))}
                  selectedPdfIndex={pdfIndex}
                  onSelectPdfIndex={(idx) => handlePdfIndexChange(idx)}
                  billsRows={billEntries.map(([billId, billData], index) => ({
                    key: billId,
                    label: `Bill ${index + 1}`,
                    statusLabel: billHasParseError(billData)
                      ? "failed"
                      : (billData?.status ?? "—"),
                    confirmed: billData?.status === "confirmed",
                    failed: billHasParseError(billData),
                    billId,
                    retryDisabled:
                      !billHasParseError(billData) &&
                      !parseAdditionalContextChangedSinceLastParse(
                        jsonData.job_id,
                        currentPdfId,
                      ),
                  }))}
                  selectedBillIndex={billIndex}
                  onSelectBillIndex={(idx) => {
                    if (retryPending) return;
                    setBillIndex(idx);
                  }}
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
                        onContextChange={bumpParseContextFromEditor}
                      />
                    ) : null
                  }
                />
              </div>

              <button
                type="button"
                disabled={analysisDisabled}
                onClick={() => {
                  if (!analysisDisabled) {
                    openAnalysisModal();
                  }
                }}
                title={
                  analysisDisabled && !analysisPending && !confirmPending
                    ? failedBillsPresent
                      ? "Resolve failed bills before running analysis"
                      : !allReviewableBillsConfirmed
                        ? "Cannot perform analysis until all bills are confirmed"
                        : undefined
                    : undefined
                }
                className={[
                  "mt-3 w-full rounded-xl px-6 py-3 text-sm font-bold shadow-lg",
                  analysisDisabled
                    ? "cursor-not-allowed bg-background/50 text-black/50"
                    : "cursor-pointer bg-background text-black hover:opacity-90",
                ].join(" ")}
              >
                {analysisPending ? "Running Analysis..." : "Analysis"}
              </button>
          </>
        }
        pdf={
          <>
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
          </>
        }
        rightPanel={
          <>
              <div className={VERIFY_HEADER}>
                <div className="min-w-0 flex-1">
                  <h2 className={VERIFY_TITLE}>Human verification</h2>
                </div>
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
                    color="#000000"
                    className="h-8 w-8 fill-black sm:h-9 sm:w-9"
                  />
                </button>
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
                    {pdfIndexForApi >= 0 && billSubIndexForApi >= 0 ? (
                      <ParsedEditForm
                        key={`${currentPdfId}-${currentBillId}`}
                        subPDFindex={billSubIndexForApi}
                        pdfindex={pdfIndexForApi}
                        updateField={updateBillField}
                        disabled={retryPending}
                        renameKey={(path, newKey) =>
                          renameBillKey(
                            pdfIndexForApi,
                            billSubIndexForApi,
                            path,
                            newKey,
                          )
                        }
                        name={currentBill[0]}
                        data={currentBill[1]}
                        json_data={jsonData}
                      />
                    ) : null}
                  </>
                ) : (
                  <p className="text-base text-text_color/60">
                    Select a bill above to edit parsed fields.
                  </p>
                )}
              </div>

              {!currentPdfPrefetchFailed ? (
                <div className="mt-3 flex shrink-0 flex-col gap-2">
                  <button
                    type="button"
                    disabled={!canUpdateSelectedParsedBill}
                    onClick={() => {
                      if (!canUpdateSelectedParsedBill || !currentBillId) return;
                      updateBill(
                        jsonData.job_id,
                        currentBillId,
                        currentBillData,
                      );
                    }}
                    className={[
                      "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                      canUpdateSelectedParsedBill
                        ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                        : "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50",
                    ].join(" ")}
                  >
                    {confirmPending ? "Saving..." : "Update"}
                  </button>
                  <button
                    type="button"
                    disabled={!canConfirmSelectedParsedBill}
                    onClick={() => {
                      if (!canConfirmSelectedParsedBill) return;
                      setConfirmPromptOpen(true);
                    }}
                    className={[
                      "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                      canConfirmSelectedParsedBill
                        ? "cursor-pointer bg-background text-black hover:opacity-90"
                        : "cursor-not-allowed bg-background/50 text-black/50",
                    ].join(" ")}
                  >
                    {currentBillConfirmed ? "Confirmed" : "Confirm"}
                  </button>
                </div>
              ) : null}
          </>
        }
      />
      {analysisOpen ? (
        <AnalysisModal
          analysisData={analysisData}
          analysisPending={analysisPending}
          analysisError={analysisError}
          onClose={() => {
            if (!analysisPending) {
              setPopUpView("");
            }
          }}
        />
      ) : null}

      <ConfirmActionModal
        open={confirmPromptOpen}
        busy={confirmPending || retryPending}
        onCancel={() => setConfirmPromptOpen(false)}
        onConfirm={() => {
          if (!canConfirmSelectedParsedBill) return;
          setConfirmPromptOpen(false);
          confirmJob(jsonData.job_id, currentBillId, currentBillData);
        }}
      />
    </HumanVerifyModalPortal>
  );
}
