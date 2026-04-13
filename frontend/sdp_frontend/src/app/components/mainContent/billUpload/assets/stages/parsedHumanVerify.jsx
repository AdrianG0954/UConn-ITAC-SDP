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
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import HumanVerifyThreeColumnLayout from "../humanVerifyThreeColumnLayout";
import LeftVerifySidebar from "../LeftVerifySidebar";
import ParseAdditionalContextSection, {
  ensureParseAdditionalContextBaseline,
  parseAdditionalContextChangedSinceLastParse,
  recordParseRequestContextSnapshots,
  withOptionalAdditionalContext,
} from "../ParseAdditionalContextSection";
import ConfirmActionModal from "../ConfirmActionModal";
import { buildPdfIframeSrc } from "../humanVerifyPdfIframeSrc";
import {
  FORM_SCROLL,
  LOAD_BLOCK,
  TITLE_PDFS,
  VERIFY_HEADER,
  VERIFY_TITLE,
} from "../humanVerifyModalTokens";
import ParsedEditForm from "./parsedEditForm";
import AnalysisModal from "./analysisModal";
import {
  cloneJobPayload,
  enrichJobPayloadWithParsedBillValidation,
  mergeParseResponseIntoJobState,
  normalizeParsedResponsePayload,
  parsedBillRecordFromApiGet,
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

function billMatchesFilterSelection(filteredBillIds, billId) {
  if (filteredBillIds === null) return true;
  return filteredBillIds.has(String(billId));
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
  const [filterPending, setFilterPending] = useState(false);
  const [filteredBillIds, setFilteredBillIds] = useState(null);
  const [analysisPending, setAnalysisPending] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [analysisError, setAnalysisError] = useState("");
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [showFilterConfirmModal, setShowFilterConfirmModal] = useState(false);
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
    setFilteredBillIds(null);
    setAnalysisOpen(false);
    setAnalysisData(null);
    setAnalysisError("");
    setShowFilterConfirmModal(false);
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
    const bills = Object.entries(jsonData.data?.[pdfName]?.bills || {})
      .filter(([billId]) =>
        billMatchesFilterSelection(filteredBillIds, billId)
      )
      .map(([, bill]) => bill);
  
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

    setFilteredBillIds(null);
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
  const visiblePdfKeys = filteredBillIds
    ? pdfKeys.filter((pdfId) =>
        Object.keys(pdfEntries[pdfId]?.bills || {}).some((billId) =>
          filteredBillIds.has(String(billId)),
        ),
      )
    : pdfKeys;
  const currentPdfId = visiblePdfKeys[pdfIndex];
  const currentPdf = currentPdfId ? pdfEntries[currentPdfId] : {};
  const billEntries = Object.entries(currentPdf?.bills || {}).filter(
    ([billId]) => billMatchesFilterSelection(filteredBillIds, billId),
  );
  const currentBill = billIndex != null ? billEntries[billIndex] : null;
  const currentBillId = currentBill?.[0] ?? null;
  const currentBillData = currentBill?.[1] ?? null;
  const currentBillHasError = billHasParseError(currentBillData);
  const currentBillConfirmed = currentBillData?.status === "confirmed";
  const hasSelectedBill = currentBillId != null;
  const reviewMode = filteredBillIds === null ? "all" : "filtered";

  /** Index of the selected bill in the full (unfiltered) `bills` map — required for `updateBillField` / `renameBillKey`. */
  const billSubIndexForApi =
    currentPdfId && currentBillId != null
      ? Object.keys(pdfEntries[currentPdfId]?.bills || {}).indexOf(
          String(currentBillId),
        )
      : -1;

  const pdfIndexForApi =
    currentPdfId != null ? pdfKeys.indexOf(currentPdfId) : -1;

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
  const pdfIframeKey = `${currentPdfId ?? "pdf"}-${currentBillId ?? "overview"}-${currentBillData?.page_splits?.[0] ?? 0}`;

  const failedBillsPresent = hasFailedBills();
  const currentPdfPrefetchFailed = pdfHasPrefetchFailure(currentPdf);
  const currentPdfHasFailedBills = Object.values(currentPdf?.bills || {}).some(
    (bill) => billHasParseError(bill),
  );
  const canConfirmParsedBills =
    reviewMode === "filtered" &&
    hasSelectedBill &&
    hasAnyBills() &&
    !currentBillConfirmed;
  const reviewableBills = Object.entries(pdfEntries).flatMap(([, pdfEntry]) =>
    Object.entries(pdfEntry?.bills || {}).filter(
      ([, bill]) => !billHasParseError(bill),
    ),
  );
  const filteredBillCount = filteredBillIds?.size ?? 0;
  const confirmedFilteredBillCount =
    filteredBillIds == null
      ? 0
      : reviewableBills.filter(
          ([billId, bill]) =>
            filteredBillIds.has(String(billId)) && bill?.status === "confirmed",
        ).length;
  const allFilteredBillsConfirmed =
    reviewMode === "filtered" &&
    filteredBillCount > 0 &&
    confirmedFilteredBillCount === filteredBillCount;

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

  async function filterBillsForConfirmation() {
    try {
      setFilterPending(true);
      const response = await api.post(`/jobs/${jsonData.job_id}/bills/filter`, {});
      const nextFilteredBillIds = new Set((response || []).map((billId) => String(billId)));
      setFilteredBillIds(nextFilteredBillIds);
      setPdfIndex(0);
      setBillIndex(nextFilteredBillIds.size > 0 ? 0 : null);
      if (nextFilteredBillIds.size === 0) {
        alert("No bills were returned by the filter.");
      }
    } catch (error) {
      console.error("Failed to filter bills:", error);
      alert("Failed to filter bills, check console for details.");
    } finally {
      setFilterPending(false);
    }
  }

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

      const billIdsForAnalysis = filteredBillIds == null ? [] : Array.from(filteredBillIds);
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

              {reviewMode === "filtered" ? (
                <button
                  type="button"
                  disabled={
                    analysisPending ||
                    filterPending ||
                    confirmPending ||
                    !allFilteredBillsConfirmed
                  }
                  onClick={() => {
                    if (!analysisPending && allFilteredBillsConfirmed) {
                      openAnalysisModal();
                    }
                  }}
                  title={
                    !allFilteredBillsConfirmed
                      ? "Confirm all filtered bills before running analysis"
                      : undefined
                  }
                  className={[
                    "mt-3 w-full rounded-xl px-6 py-3 text-sm font-bold shadow-lg",
                    analysisPending ||
                    filterPending ||
                    confirmPending ||
                    !allFilteredBillsConfirmed
                      ? "cursor-not-allowed bg-background/50 text-black/50"
                      : "cursor-pointer bg-background text-black hover:opacity-90",
                  ].join(" ")}
                >
                  {analysisPending ? "Running Analysis..." : "Analysis"}
                </button>
              ) : null}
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
                    color="#FFFFFF"
                    className="h-8 w-8 fill-white sm:h-9 sm:w-9"
                  />
                </button>
              </div>

              <div className="mb-3 flex min-w-0 shrink-0 flex-wrap items-center justify-between gap-3">
                {reviewMode === "all" ? (
                  <div className="min-w-0 flex-1 rounded-xl border border-darker_foregrund/35 bg-foreground/30 px-3 py-2.5 sm:px-4">
                    <p className="text-[13px] leading-relaxed text-text_color/90 sm:text-sm">
                      <span className="font-semibold text-text_color">
                        Billing dates
                      </span>
                      <span className="text-text_color/55"> · </span>
                      <span className="text-text_color/80">
                        Check each bill&apos;s start and end dates and{" "}
                        <span className="font-semibold text-text_color">
                          Account Number
                        </span>
                        , then run{" "}
                        <span className="font-semibold text-text_color">
                          Filter Bills
                        </span>{" "}
                        and confirm the filtered set to finish this step.
                      </span>
                    </p>
                  </div>
                ) : (
                  <div className="min-w-0 flex-1 rounded-xl border border-darker_foregrund/35 bg-foreground/30 px-3 py-2.5 sm:px-4">
                    <p className="text-[13px] leading-relaxed text-text_color/90 sm:text-sm">
                      <span className="font-semibold text-text_color">
                        After filtering
                      </span>
                      <span className="text-text_color/55"> · </span>
                      <span className="text-text_color/80">
                        If you change a parsed field, click{" "}
                        <span className="font-semibold text-text_color">
                          Update
                        </span>{" "}
                        on that bill to save it, then confirm all filtered bills
                        before running{" "}
                        <span className="font-semibold text-text_color">
                          Analysis
                        </span>
                        .
                      </span>
                    </p>
                  </div>
                )}
                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  {reviewMode === "all" ? (
                    <button
                      type="button"
                      disabled={failedBillsPresent || filterPending}
                      onClick={() => {
                        if (!failedBillsPresent) {
                          setShowFilterConfirmModal(true);
                        }
                      }}
                      className={[
                        "rounded-xl px-4 py-2 text-sm font-semibold shadow-sm",
                        !failedBillsPresent && !filterPending
                          ? "cursor-pointer bg-background text-black hover:opacity-90"
                          : "cursor-not-allowed bg-background/50 text-black/50",
                      ].join(" ")}
                    >
                      {filterPending ? "Filtering..." : "Filter Bills"}
                    </button>
                  ) : null}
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
                          confirmPending ||
                          retryPending
                        }
                        onClick={() => {
                          if (!currentBillId || currentBillConfirmed || retryPending) return;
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
                        disabled={!canConfirmParsedBills || confirmPending || retryPending}
                        title={
                          reviewMode === "all" && !currentBillHasError
                            ? "Run Filter Bills first. Confirm is only available after filtering."
                            : undefined
                        }
                        onClick={() => {
                          if (!canConfirmParsedBills || retryPending) return;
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

      {showFilterConfirmModal ? (
        <div className="fixed inset-0 z-[10020] flex items-center justify-center bg-black/30 px-4">
          <div className="w-full max-w-md rounded-2xl border-2 border-darker_foregrund bg-white p-6 text-black shadow-xl">
            <h2 className="text-xl font-semibold">Filter Bills?</h2>
            <p className="mt-3 text-sm text-black/70">
              Filtering uses parsed billing dates. Please verify each bill&apos;s
              dates and{" "}
              <span className="font-semibold text-black">Account Number</span>{" "}
              before continuing.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setShowFilterConfirmModal(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={filterPending}
                onClick={() => {
                  setShowFilterConfirmModal(false);
                  filterBillsForConfirmation();
                }}
                className="rounded-lg border border-slate-400 px-4 py-2 text-sm font-medium text-slate-800 transition-colors hover:border-slate-600 hover:bg-slate-100 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
              >
                Continue
              </button>
            </div>
          </div>
        </div>
      ) : null}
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
