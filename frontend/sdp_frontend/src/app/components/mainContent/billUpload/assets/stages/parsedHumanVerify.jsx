"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { CloseIcon } from "@/svg_icons";
import PDFListItem from "../pdfListItem";
import PDFListItemWithPages from "../pdfListItemWithPages";
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import { buildPdfIframeSrc } from "../humanVerifyPdfIframeSrc";
import {
  CLOSE_BTN,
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
import { cloneJobPayload, parseConfirmRequestBody } from "../humanVerifyJobHelpers";
import {
  fetchParsedPdfRow,
  revokeBlobUrlsInHumanVerifyPayload,
} from "../humanVerifyPdfAttachment";

/**
 * Post-parse human verification. Same shell as classification; `jsonData` is source of truth.
 */
export default function ParsedHumanVerify({ data, setPopUpView, api }) {
  const [jsonData, setJsonData] = useState(data);
  const [verificationCheck, setVerificationCheck] = useState({});
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);

  const jsonDataRef = useRef(jsonData);
  jsonDataRef.current = jsonData;

  useLayoutEffect(() => {
    setJsonData((prev) => {
      revokeBlobUrlsInHumanVerifyPayload(prev);
      return cloneJobPayload(data);
    });
  }, [data]);

  useEffect(() => {
    let cancelled = false;
    const urlsCreatedHere = [];

    async function attachAllPdfBlobs() {
      const next = cloneJobPayload(data);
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

  function markBillClicked(pdfName, billName) {
    setVerificationCheck((prev) => {
      const next = { ...prev };
      if (!next[pdfName]) next[pdfName] = new Set();
      next[pdfName].add(billName);
      return next;
    });
  }

  function isPdfComplete(pdfName) {
    const n = Object.keys(jsonData.data?.[pdfName]?.bills || {}).length;
    const clicked = verificationCheck[pdfName]?.size || 0;
    return clicked === n && n > 0;
  }

  function areAllPdfsComplete() {
    if (!jsonData?.data) return false;
    return Object.keys(jsonData.data).every((name) => isPdfComplete(name));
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

  async function confirmJob(jobId) {
    try {
      const billsToConfirm = parseConfirmRequestBody(jsonData);
      if (billsToConfirm.length === 0) {
        console.warn("No bills to confirm");
        return;
      }
      await api.patch(`/jobs/${jobId}/bills/confirm-parse`, billsToConfirm, {
        headers: { "Content-Type": "application/json" },
      });
      alert("Bills confirmed successfully!");
    } catch (error) {
      console.error("Failed to confirm bills:", error);
      alert("Failed to confirm bills, check console for details.");
    }
  }

  const pdfEntries = jsonData.data || {};
  const pdfKeys = Object.keys(pdfEntries);
  const currentPdf = pdfKeys[pdfIndex]
    ? jsonData.data[pdfKeys[pdfIndex]]
    : {};
  const billEntries = Object.entries(currentPdf.bills || {});
  const currentBill = billIndex != null ? billEntries[billIndex] : null;

  const pdfIframeSrc = buildPdfIframeSrc(
    currentPdf.pdfImage,
    currentBill?.[1]?.page_splits?.[0],
  );
  const pdfIframeKey = `${pdfKeys[pdfIndex] ?? "pdf"}-${currentBill?.[0] ?? "overview"}-${currentBill?.[1]?.page_splits?.[0] ?? 0}`;

  const parseReviewComplete = areAllPdfsComplete();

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
              <h2 className={TITLE_PDFS}>PDFs</h2>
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
                    />
                  </div>
                ))}
              </div>
            </section>

            <section className={`shrink-0 ${PANEL}`}>
              <h2 className={TITLE_BILLS}>Bills</h2>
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
                        verificationCheck={verificationCheck}
                        setSubPDFindex={(i) => {
                          setBillIndex(i);
                          markBillClicked(pdfName, billName);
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
                  disabled={!parseReviewComplete}
                  onClick={() => {
                    if (parseReviewComplete) confirmJob(jsonData.job_id);
                  }}
                  className={`${CONFIRM_BTN} ${
                    parseReviewComplete
                      ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                      : "cursor-not-allowed opacity-50"
                  }`}
                >
                  Confirm
                </button>
              </div>

              <div className={FORM_SCROLL}>
                {currentBill ? (
                  <ParsedEditForm
                    subPDFindex={billIndex}
                    pdfindex={pdfIndex}
                    updateField={updateBillField}
                    name={currentBill[0]}
                    data={currentBill[1]}
                    json_data={jsonData}
                  />
                ) : (
                  <p className="text-base text-text_color/60">
                    Select a bill above to edit parsed fields.
                  </p>
                )}
              </div>
            </section>
          </aside>

          <button
            type="button"
            aria-label="Close"
            onClick={() => setPopUpView("")}
            className={CLOSE_BTN}
          >
            <CloseIcon color="#FFFFFF" className="h-10 w-10 fill-white sm:h-11 sm:w-11" />
          </button>
        </div>
      </div>
    </HumanVerifyModalPortal>
  );
}
