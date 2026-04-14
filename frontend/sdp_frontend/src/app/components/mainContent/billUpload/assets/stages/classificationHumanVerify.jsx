"use client";

/**
 * Classification human-verify modal: job payload in local state, PDF/bill sidebar, iframe preview,
 * per-bill type + page split editing, confirm/retry/delete flows, then “Parse” when all bills confirmed.
 */

import {
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { CloseIcon } from "@/svg_icons";
import { ExclamationTriangleIcon, TrashIcon } from "@heroicons/react/24/solid";
import HumanVerifyModalPortal from "../modals/HumanVerifyModalPortal";
import HumanVerifyThreeColumnLayout from "../verify/HumanVerifyThreeColumnLayout";
import LeftVerifySidebar from "../verify/LeftVerifySidebar";
import { buildPdfIframeSrc } from "../utils/humanVerifyPdfIframeSrc";
import ConfirmActionModal from "../modals/ConfirmActionModal";
import ParseAdditionalContextSection, {
  recordParseRequestContextSnapshots,
  withOptionalAdditionalContext,
} from "../ParseAdditionalContextSection";
import {
  FORM_SCROLL,
  LOAD_BLOCK,
  TITLE_PDFS,
  VERIFY_HEADER,
  VERIFY_TITLE,
} from "../utils/humanVerifyModalTokens";
import ClassificationEditForm from "./classificationEditForm";
import {
  billRecordFromApiGet,
  classificationConfidenceBadgeClass,
  cloneJobPayloadWithClassificationDefaults,
  everyClassificationBillConfirmed,
  hasAnyClassificationFailure,
  mergeRetryClassificationIntoJobPayload,
} from "../utils/humanVerifyJobHelpers";
import {
  fetchClassificationPdfRow,
  revokeBlobUrlsInHumanVerifyPayload,
} from "../utils/humanVerifyPdfAttachment";
import { GlobalDataContext } from "@/data/globalData";
import { buildParseIdempotencyKey } from "@/data/idempotencyKeys";

const BILL_TYPES = ["ELECTRICITY", "WATER", "GAS", "FUEL"];

const SIDEBAR_ADD_BILL_ROW = 0;

const CLASSIFICATION_ERROR_CALLOUT =
  "rounded-md border border-red-500/35 bg-red-500/18 px-3 py-2 text-sm leading-relaxed text-text_color shadow-[inset_0_1px_0_0_rgba(255,255,255,0.04)]";

// --- Small pure helpers (page bounds, PDF “complete” check) ---

function clampPage(value, maxPage) {
  if (!Number.isFinite(value)) return 1;
  return Math.min(maxPage, Math.max(1, value));
}

function buildDefaultAddBillForm(pdfEntry) {
  const pageLimit = Math.max(1, Number(pdfEntry?.pageCount) || 1);
  const startPage = 1;
  const endPage = pageLimit;

  return {
    billType: "ELECTRICITY",
    startPage,
    endPage,
  };
}

function isClassificationPdfComplete(pdfEntry) {
  const bills = Object.values(pdfEntry?.info || {});
  return (
    bills.length > 0 && bills.every((bill) => bill?.status === "confirmed")
  );
}

// --- Add-bill modal (type + page range); opened from sidebar “Add bill” row ---

function AddBillModal({
  form,
  setForm,
  onCancel,
  onSubmit,
  disabled,
  maxPage,
}) {
  const pageLimit = Math.max(1, Number(maxPage) || 1);
  const startPage = clampPage(Number(form.startPage), pageLimit);
  const endPage = clampPage(Number(form.endPage), pageLimit);

  const handleStartPageChange = (value) => {
    const nextStart = clampPage(value, pageLimit);
    const nextEnd = Math.max(nextStart, endPage);
    setForm((prev) => ({
      ...prev,
      startPage: nextStart,
      endPage: nextEnd,
    }));
  };

  const handleEndPageChange = (value) => {
    const nextEnd = clampPage(value, pageLimit);
    const nextStart = Math.min(startPage, nextEnd);
    setForm((prev) => ({
      ...prev,
      startPage: nextStart,
      endPage: nextEnd,
    }));
  };

  return (
    <div className="fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4">
      <div className="w-full max-w-lg rounded-2xl bg-foreground p-6 text-text_color shadow-lg">
        <div className="mb-6">
          <h3 className="text-xl font-semibold">Add bill</h3>
        </div>

        <div className="flex w-full flex-col gap-6">
          <section>
            <h4 className="mb-3 text-base font-medium uppercase tracking-wide text-text_color/70">
              New bill type
            </h4>
            <select
              value={form.billType}
              disabled={disabled}
              className="w-full rounded-md border-b-2 border-zinc-400 bg-white px-4 py-3 text-base text-black"
              onChange={(e) => {
                setForm((prev) => ({ ...prev, billType: e.target.value }));
              }}
            >
              {BILL_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </section>

          <section>
            <h4 className="mb-3 text-base font-medium uppercase tracking-wide text-text_color/70">
              Page range
            </h4>
            <div className="flex flex-wrap items-end gap-8 rounded-md border-b-2 border-zinc-400 pb-4">
              <label className="flex flex-col gap-2 text-base text-text_color">
                <span>Start page</span>
                <input
                  type="number"
                  min={1}
                  max={Math.max(1, endPage)}
                  disabled={disabled}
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
                  disabled={disabled}
                  value={endPage}
                  className="w-24 rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black"
                  onChange={(e) => {
                    handleEndPageChange(Number(e.target.value));
                  }}
                />
              </label>
            </div>
          </section>

          <div className="flex items-center justify-between gap-3">
            <button
              type="button"
              disabled={disabled}
              onClick={onCancel}
              className="cursor-pointer rounded-md border border-zinc-500 px-4 py-2 text-sm text-text_color hover:bg-white/5"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={disabled}
              onClick={onSubmit}
              className={`rounded-md px-4 py-2 text-sm ${
                disabled
                  ? "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50"
                  : "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
              }`}
            >
              {disabled ? "Adding..." : "Add bill"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// --- Main component: three-column shell, local JSON state, API patch/parse/retry ---

export default function ClassificationHumanVerify({
  data,
  setPopUpView,
  api,
  setParsedResponse,
}) {
  const [jsonData, setJsonData] = useState(data);
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);
  const [pdfsOpen, setPdfsOpen] = useState(true);
  const [billsOpen, setBillsOpen] = useState(true);
  const [contextOpen, setContextOpen] = useState(true);
  const [isAddingBill, setIsAddingBill] = useState(false);
  const [addBillForm, setAddBillForm] = useState({
    billType: "ELECTRICITY",
    startPage: 1,
    endPage: 1,
  });
  const [billActionPending, setBillActionPending] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [retryPending, setRetryPending] = useState(false);
  const [retryJobErrorMessage, setRetryJobErrorMessage] = useState(null);
  const [exitConfirmOpen, setExitConfirmOpen] = useState(false);
  const [confirmPromptOpen, setConfirmPromptOpen] = useState(false);

  const { userEmail } = useContext(GlobalDataContext);

  const jsonDataRef = useRef(jsonData);
  jsonDataRef.current = jsonData;

  useLayoutEffect(() => {
    setJsonData((prev) => {
      revokeBlobUrlsInHumanVerifyPayload(prev);
      return cloneJobPayloadWithClassificationDefaults(data);
    });
  }, [data]);

  useEffect(() => {
    let cancelled = false;
    const urlsCreatedHere = [];

    async function attachAllPdfBlobs() {
      const next = cloneJobPayloadWithClassificationDefaults(data);
      for (const [imageId, entry] of Object.entries(next.data)) {
        try {
          const { row, blobUrl } = await fetchClassificationPdfRow(
            api,
            imageId,
            entry,
          );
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
    if (nextIndex === pdfIndex) return;
    setBillIndex(0);
    setIsAddingBill(false);
    setDeleteTarget(null);
  }

  async function parseJob(jobId) {
    try {
      setPopUpView("loading");
      const billsRes = await api.get(`/jobs/${jobId}/bills`);
      const parseBody = Object.entries(billsRes.data)
        .filter(([, bill_ids]) => bill_ids.length > 0)
        .map(([image_id, bill_ids]) =>
          withOptionalAdditionalContext(jobId, image_id, {
            image_id,
            bill_ids,
          }),
        );
      const parsed = await api.post(`/jobs/${jobId}/parse`, parseBody, {
        "Idempotency-Key": buildParseIdempotencyKey(jobId, userEmail),
      });
      recordParseRequestContextSnapshots(jobId, parseBody);
      setParsedResponse(parsed);
      setPopUpView("humanVerify2");
    } catch (error) {
      console.error("Failed to parse job:", error);
      alert("Failed to parse job, check console for details.");
      setPopUpView(null);
    }
  }

  async function runClassificationRetry(imageIds) {
    if (imageIds.length === 0) return;
    setRetryPending(true);
    setRetryJobErrorMessage(null);
    try {
      const jobId = jsonDataRef.current?.job_id;
      if (!jobId) return;
      const resp = await api.post(
        `/jobs/${jobId}/classification/retry`,
        imageIds,
      );
      const merged = mergeRetryClassificationIntoJobPayload(
        jsonDataRef.current,
        resp,
      );
      setJsonData(merged);
      const succeededIds = Object.entries(resp.data || {})
        .filter(([, v]) => !v.error)
        .map(([id]) => id);
      for (const imageId of succeededIds) {
        const entry = merged.data[imageId];
        if (!entry) continue;
        try {
          const { row } = await fetchClassificationPdfRow(api, imageId, entry);
          setJsonData((prev) => ({
            ...prev,
            data: {
              ...prev.data,
              [imageId]: { ...prev.data[imageId], ...row },
            },
          }));
        } catch (e) {
          console.error("Failed to load PDF after retry:", e);
        }
      }
      if (resp.error && resp.error_message) {
        setRetryJobErrorMessage(resp.error_message);
      }
    } catch (e) {
      console.error(e);
      alert(e?.message || "Classification retry failed.");
    } finally {
      setRetryPending(false);
    }
  }

  function requestClose() {
    if (retryPending) return;
    if (hasAnyClassificationFailure(jsonData)) {
      setExitConfirmOpen(true);
    } else {
      setPopUpView("");
    }
  }

  function updateBillTypeName(pdfIdx, billIdx, newName) {
    setJsonData((prev) => {
      const copy = { ...prev };
      const pdfName = Object.keys(copy.data)[pdfIdx];
      const billName = Object.keys(copy.data[pdfName].info)[billIdx];
      copy.data = { ...copy.data };
      copy.data[pdfName] = { ...copy.data[pdfName] };
      copy.data[pdfName].info = { ...copy.data[pdfName].info };
      copy.data[pdfName].info[billName] = {
        ...copy.data[pdfName].info[billName],
        bill_type: {
          ...copy.data[pdfName].info[billName].bill_type,
          name: newName,
          confidence: null,
        },
      };
      return copy;
    });
  }

  function updateSplit(pdfIdx, billIdx, newSplit) {
    setJsonData((prev) => {
      const copy = { ...prev };
      const pdfName = Object.keys(copy.data)[pdfIdx];
      const billName = Object.keys(copy.data[pdfName].info)[billIdx];
      copy.data = { ...copy.data };
      copy.data[pdfName] = { ...copy.data[pdfName] };
      copy.data[pdfName].info = { ...copy.data[pdfName].info };
      copy.data[pdfName].info[billName] = {
        ...copy.data[pdfName].info[billName],
        pages: newSplit,
      };
      return copy;
    });
  }

  function openAddBillForm() {
    const pdfEntries = jsonData.data || {};
    const pdfKeys = Object.keys(pdfEntries);
    const pdfKey = pdfKeys[pdfIndex];
    if (!pdfKey) return;

    setAddBillForm(buildDefaultAddBillForm(pdfEntries[pdfKey]));
    setBillIndex(null);
    setIsAddingBill(true);
  }

  async function addBill(jobId, imageId) {
    const pageStart = Number(addBillForm.startPage);
    const pageEnd = Number(addBillForm.endPage);

    if (
      !Number.isInteger(pageStart) ||
      !Number.isInteger(pageEnd) ||
      pageStart < 1 ||
      pageEnd < pageStart
    ) {
      alert("Please enter a valid page range.");
      return;
    }

    try {
      setBillActionPending(true);
      const res = await api.post("/bill", {
        job_id: jobId,
        image_id: imageId,
        bill_type_enum: addBillForm.billType.toLowerCase(),
        page_start: pageStart - 1,
        page_end: pageEnd - 1,
      });
      const savedBill = billRecordFromApiGet(
        await api.get(`/bill/${res.bill_id}`),
      );

      const nextBillIndex = Object.keys(
        jsonData.data?.[imageId]?.info || {},
      ).length;

      setJsonData((prev) => {
        const next = { ...prev, data: { ...prev.data } };
        const currentPdf = next.data[imageId];
        const nextInfo = { ...(currentPdf?.info || {}) };
        nextInfo[res.bill_id] = {
          ...savedBill,
          status: "awaiting_confirmation",
        };
        next.data[imageId] = {
          ...currentPdf,
          info: nextInfo,
          error: false,
          error_message: undefined,
        };
        return next;
      });

      setBillIndex(nextBillIndex);
      setIsAddingBill(false);
    } catch (error) {
      console.error("Failed to add bill:", error);
      alert("Failed to add bill, check console for details.");
    } finally {
      setBillActionPending(false);
    }
  }

  async function deleteBill(pdfKey, targetBillId, targetBillIndex) {
    try {
      setBillActionPending(true);
      await api.delete(`/bill/${targetBillId}`);

      setJsonData((prev) => {
        const next = { ...prev, data: { ...prev.data } };
        const currentPdf = next.data[pdfKey];
        const nextInfo = { ...(currentPdf?.info || {}) };
        delete nextInfo[targetBillId];
        next.data[pdfKey] = {
          ...currentPdf,
          info: nextInfo,
        };
        return next;
      });

      const currentPdfKey = Object.keys(jsonData.data || {})[pdfIndex];
      if (currentPdfKey === pdfKey) {
        if (billIndex === targetBillIndex) setBillIndex(null);
        else if (billIndex != null && billIndex > targetBillIndex) {
          setBillIndex((prev) => (prev == null ? prev : prev - 1));
        }
      }

      setDeleteTarget(null);
    } catch (error) {
      console.error("Failed to delete bill:", error);
      alert("Failed to delete bill, check console for details.");
    } finally {
      setBillActionPending(false);
    }
  }

  async function confirmCurrentBill(jobId, pdfKey, billId, bill) {
    try {
      await api.patch(`/jobs/${jobId}/bills/${billId}`, {
        bill_status: "confirmed",
        bill_split: bill.pages || [0, 0],
        bill_type_enum: bill.bill_type?.name?.toLowerCase() ?? "unknown",
      });
      setJsonData((prev) => {
        const copy = { ...prev, data: { ...prev.data } };
        copy.data[pdfKey] = { ...copy.data[pdfKey] };
        copy.data[pdfKey].info = { ...copy.data[pdfKey].info };
        copy.data[pdfKey].info[billId] = {
          ...copy.data[pdfKey].info[billId],
          status: "confirmed",
        };
        return copy;
      });
      alert("Bill classification confirmed.");
    } catch (error) {
      console.error("Failed to confirm bill:", error);
      alert("Failed to confirm bill, check console for details.");
    }
  }

  async function updateCurrentBill(jobId, billId, bill) {
    try {
      await api.patch(`/jobs/${jobId}/bills/${billId}`, {
        bill_split: bill.pages || [0, 0],
        bill_type_enum: bill.bill_type?.name?.toLowerCase() ?? "unknown",
      });
      alert("Bill updated.");
    } catch (error) {
      console.error("Failed to update bill:", error);
      alert("Failed to update bill, check console for details.");
    }
  }

  const pdfEntries = jsonData.data || {};
  const pdfKeys = Object.keys(pdfEntries);
  const currentPdf = pdfKeys[pdfIndex] ? jsonData.data[pdfKeys[pdfIndex]] : {};
  const billEntries = Object.entries(currentPdf.info || {});
  const currentBill = billIndex != null ? billEntries[billIndex] : null;

  // Auto-select first bill when opening the modal (or when bills appear).
  useEffect(() => {
    if (billIndex == null && billEntries.length > 0) {
      setBillIndex(0);
    }
  }, [billEntries.length, billIndex]);

  const pdfIframeSrc = buildPdfIframeSrc(
    currentPdf.pdfImage,
    currentBill?.[1]?.pages?.[0],
  );
  const pdfIframeKey = `${pdfKeys[pdfIndex] ?? "pdf"}-${currentBill?.[0] ?? "overview"}-${currentBill?.[1]?.pages?.[0] ?? 0}`;
  const currentPdfPageLimit = Math.max(1, Number(currentPdf.pageCount) || 1);

  const parseReady = everyClassificationBillConfirmed(jsonData);
  const selectedBill = currentBill?.[1];
  const selectedBillConfirmed = selectedBill?.status === "confirmed";
  const canConfirmSelectedBill = Boolean(
    currentBill && !selectedBillConfirmed && !isAddingBill,
  );

  const failedClassificationImageIds = Object.entries(jsonData.data || {})
    .filter(([, entry]) => entry?.error === true)
    .map(([id]) => id);

  const currentPdfHasClassificationError = currentPdf?.error === true;
  const currentClassificationErrorText =
    String(currentPdf?.error_message || "").trim() || null;

  // Layout: left sidebar (PDFs/bills + Parse) | PDF iframe | right (form + Update/Confirm). Overlays below.
  return (
    <HumanVerifyModalPortal>
      <HumanVerifyThreeColumnLayout
        sidebar={
          <>
              <h2 className={`${TITLE_PDFS} mb-3`}>PDFs & Bills</h2>
              <div className="min-h-0 flex-1 overflow-y-auto pr-1">
                {retryJobErrorMessage ? (
                  <p
                    className={`mb-3 ${CLASSIFICATION_ERROR_CALLOUT}`}
                    role="alert"
                  >
                    {retryJobErrorMessage}
                  </p>
                ) : null}
                <LeftVerifySidebar
                  pdfsOpen={pdfsOpen}
                  setPdfsOpen={setPdfsOpen}
                  billsOpen={billsOpen}
                  setBillsOpen={setBillsOpen}
                  pdfRows={pdfKeys.map((pdfId, index) => ({
                    key: pdfId,
                    name: jsonData.data[pdfId].pdfName ?? `PDF ${index + 1}`,
                    complete: isClassificationPdfComplete(jsonData.data[pdfId]),
                    failed: jsonData.data[pdfId]?.error === true,
                  }))}
                  selectedPdfIndex={pdfIndex}
                  onSelectPdfIndex={(idx) => handlePdfIndexChange(idx)}
                  billsRows={[
                    {
                      key: "add-bill",
                      label: "Add Bill",
                      isAddRow: true,
                    },
                    ...Object.entries(
                      Object.values(jsonData.data || {})[pdfIndex]?.info || {},
                    ).map(([billId, billData], index) => {
                      const c = billData?.bill_type?.confidence;
                      const showConf =
                        typeof c === "number" &&
                        Number.isFinite(c) &&
                        c >= 0 &&
                        c <= 1;
                      return {
                        key: billId,
                        label: (
                          <>
                            Bill {index + 1}
                            {showConf ? (
                              <span
                                className={`ml-1.5 inline align-middle text-[11px] ${classificationConfidenceBadgeClass(c)}`}
                              >
                                {Math.round(c * 100)}%
                              </span>
                            ) : null}
                          </>
                        ),
                        confirmed: billData?.status === "confirmed",
                        failed: false,
                        billId,
                        pdfKey: pdfKeys[pdfIndex],
                        billIndex: index,
                      };
                    }),
                  ]}
                  selectedBillIndex={billIndex == null ? null : billIndex + 1}
                  onSelectBillIndex={(idx) => {
                    if (idx === SIDEBAR_ADD_BILL_ROW) {
                      openAddBillForm();
                      return;
                    }
                    setIsAddingBill(false);
                    setBillIndex(idx - 1);
                  }}
                  onAddBill={() => openAddBillForm()}
                  onDeleteBill={(bill) => {
                    if (!bill?.pdfKey || !bill?.billId) return;
                    setDeleteTarget({
                      pdfKey: bill.pdfKey,
                      billId: bill.billId,
                      billIndex: bill.billIndex,
                    });
                  }}
                  deleteBillDisabled={billActionPending || retryPending}
                  hasPdfFailures={failedClassificationImageIds.length > 0}
                  hasBillFailures={
                    currentPdfHasClassificationError &&
                    Boolean(pdfKeys[pdfIndex])
                  }
                  onRetryAllFailedPdfs={() =>
                    runClassificationRetry(failedClassificationImageIds)
                  }
                  onRetryAllFailedBills={
                    currentPdfHasClassificationError && pdfKeys[pdfIndex]
                      ? () => runClassificationRetry([pdfKeys[pdfIndex]])
                      : null
                  }
                  retryPending={retryPending}
                  additionalSection={
                    pdfKeys[pdfIndex] ? (
                      <ParseAdditionalContextSection
                        key={`${jsonData.job_id}:${pdfKeys[pdfIndex]}`}
                        jobId={jsonData.job_id}
                        imageId={pdfKeys[pdfIndex]}
                        enabled={parseReady}
                        open={contextOpen}
                        setOpen={setContextOpen}
                      />
                    ) : null
                  }
                />
              </div>

              <button
                type="button"
                onClick={() => {
                  if (parseReady) parseJob(jsonData.job_id);
                }}
                disabled={!parseReady}
                className={[
                  "mt-3 w-full rounded-xl px-6 py-3 text-sm font-bold shadow-lg",
                  parseReady
                    ? "cursor-pointer bg-background text-black hover:opacity-90"
                    : "cursor-not-allowed bg-background/50 text-black/50",
                ].join(" ")}
              >
                Parse
              </button>
          </>
        }
        pdf={
          <>
            {pdfIframeSrc ? (
              <iframe
                key={pdfIframeKey}
                title="Classification PDF preview"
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
                <h2 className={VERIFY_TITLE}>Human verification</h2>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    aria-label="Close"
                    title={
                      retryPending
                        ? "Wait for classification retry to finish"
                        : undefined
                    }
                    disabled={retryPending}
                    onClick={requestClose}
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
              </div>

              <div className={FORM_SCROLL}>
                {currentClassificationErrorText ? (
                  <p
                    className={`mb-4 ${CLASSIFICATION_ERROR_CALLOUT}`}
                    role="alert"
                  >
                    {currentClassificationErrorText}
                  </p>
                ) : null}
                {currentBill ? (
                  <ClassificationEditForm
                    key={`${pdfKeys[pdfIndex]}-${currentBill[0]}`}
                    subPDFindex={billIndex}
                    pdfindex={pdfIndex}
                    updateBillTypeName={updateBillTypeName}
                    updateSplit={updateSplit}
                    maxPage={currentPdfPageLimit}
                    name={currentBill[0]}
                    data={currentBill[1]}
                  />
                ) : (
                  <p className="text-base text-text_color/60">
                    {currentPdfHasClassificationError
                      ? "Retry classification or add a bill manually."
                      : "Select a bill above to review type and page range."}
                  </p>
                )}
              </div>

              <div className="mt-3 flex shrink-0 flex-col gap-2">
                <button
                  type="button"
                  disabled={
                    !currentBill ||
                    selectedBillConfirmed ||
                    retryPending ||
                    billActionPending ||
                    isAddingBill
                  }
                  onClick={() => {
                    if (!currentBill || selectedBillConfirmed) return;
                    updateCurrentBill(
                      jsonData.job_id,
                      currentBill[0],
                      currentBill[1],
                    );
                  }}
                  className={[
                    "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                    currentBill &&
                    !selectedBillConfirmed &&
                    !retryPending &&
                    !billActionPending &&
                    !isAddingBill
                      ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                      : "cursor-not-allowed bg-darker_foregrund/40 text-text_color/50",
                  ].join(" ")}
                >
                  Update
                </button>
                <button
                  type="button"
                  disabled={!canConfirmSelectedBill}
                  onClick={() => {
                    if (!canConfirmSelectedBill || !currentBill) return;
                    setConfirmPromptOpen(true);
                  }}
                  className={[
                    "w-full rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm",
                    canConfirmSelectedBill
                      ? "cursor-pointer bg-background text-black hover:opacity-90"
                      : "cursor-not-allowed bg-background/50 text-black/50",
                  ].join(" ")}
                >
                  {selectedBillConfirmed ? "Confirmed" : "Confirm"}
                </button>
              </div>
          </>
        }
        belowShell={
          <>
        {/* Stacked overlays (higher z than shell): delete bill, add-bill form, confirm/discard */}
        {deleteTarget && (
          <div className="fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4">
            <div className="w-full max-w-sm rounded-xl bg-white p-6 text-black shadow-lg">
              <div className="mb-4 flex items-center gap-3">
                <TrashIcon className="h-8 w-8 text-red-600" />
                <h3 className="text-lg font-semibold">Delete bill?</h3>
              </div>
              <p className="mb-6 text-sm">
                This bill will be removed from the job and will need to be
                recreated if deleted by mistake.
              </p>
              <div className="flex items-center justify-between gap-3">
                <button
                  type="button"
                  disabled={billActionPending}
                  className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2"
                  onClick={() => setDeleteTarget(null)}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={billActionPending}
                  className={`rounded-md px-4 py-2 text-white ${
                    billActionPending
                      ? "cursor-not-allowed bg-red-400"
                      : "cursor-pointer bg-red-600 hover:bg-red-700"
                  }`}
                  onClick={() =>
                    deleteBill(
                      deleteTarget.pdfKey,
                      deleteTarget.billId,
                      deleteTarget.billIndex,
                    )
                  }
                >
                  {billActionPending ? "Deleting..." : "Delete"}
                </button>
              </div>
            </div>
          </div>
        )}

        {isAddingBill && (
          <AddBillModal
            form={addBillForm}
            setForm={setAddBillForm}
            disabled={billActionPending}
            maxPage={currentPdfPageLimit}
            onCancel={() => setIsAddingBill(false)}
            onSubmit={() => {
              const activePdfKey = pdfKeys[pdfIndex];
              if (activePdfKey) addBill(jsonData.job_id, activePdfKey);
            }}
          />
        )}

        {exitConfirmOpen && (
          <div className="fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4">
            <div className="w-full max-w-md rounded-xl bg-white p-6 text-black shadow-lg">
              <div className="mb-4 flex items-center gap-3">
                <ExclamationTriangleIcon className="h-8 w-8 text-amber-600" />
                <h3 className="text-lg font-semibold">Errors present</h3>
              </div>
              <p className="mb-6 text-sm">
                There are still classification failures. If a detailed error
                message is visible for a PDF, leaving now will discard that
                message. You can still open this job again later and retry
                failed PDFs as needed.
              </p>
              <div className="flex items-center justify-end gap-3">
                <button
                  type="button"
                  className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2 text-sm"
                  onClick={() => setExitConfirmOpen(false)}
                >
                  Stay
                </button>
                <button
                  type="button"
                  disabled={retryPending}
                  className={`rounded-md px-4 py-2 text-sm text-white ${
                    retryPending
                      ? "cursor-not-allowed bg-zinc-500 opacity-60"
                      : "cursor-pointer bg-zinc-800 hover:bg-zinc-900"
                  }`}
                  onClick={() => {
                    if (retryPending) return;
                    setExitConfirmOpen(false);
                    setPopUpView("");
                  }}
                >
                  Leave anyway
                </button>
              </div>
            </div>
          </div>
        )}

        <ConfirmActionModal
          open={confirmPromptOpen}
          busy={billActionPending || retryPending}
          onCancel={() => setConfirmPromptOpen(false)}
          onConfirm={() => {
            if (!canConfirmSelectedBill || !currentBill) return;
            setConfirmPromptOpen(false);
            confirmCurrentBill(
              jsonData.job_id,
              pdfKeys[pdfIndex],
              currentBill[0],
              currentBill[1],
            );
          }}
        />
          </>
        }
      />
    </HumanVerifyModalPortal>
  );
}
