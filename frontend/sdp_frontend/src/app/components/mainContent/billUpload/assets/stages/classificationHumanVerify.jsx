"use client";

import { useEffect, useState } from "react";
import { v4 as uuidv4 } from "uuid";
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
  PARSE_BTN,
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
import ClassificationEditForm from "./classificationEditForm";
import {
  everyClassificationBillConfirmed,
  withClassificationStatusDefaults,
} from "../humanVerifyJobHelpers";

/**
 * Post-classification human verification: edit bill types / page ranges, confirm per bill, then parse.
 * `jsonData` is source of truth; each bill has `status` (`awaiting_confirmation` | `confirmed`).
 * Parse runs only when every bill is `confirmed`.
 */
export default function ClassificationHumanVerify({
  data,
  setPopUpView,
  api,
  responseParsed,
}) {
  const [jsonData, setJsonData] = useState(data);
  const [pdfIndex, setPdfIndex] = useState(0);
  const [billIndex, setBillIndex] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const objectUrls = [];

    async function attachPdfBlobs() {
      const next = { ...data, data: { ...data.data } };
      for (const [imageId, entry] of Object.entries(next.data)) {
        const merged = withClassificationStatusDefaults({ ...entry });
        next.data[imageId] = merged;
        const res = await api.get(`/image/${imageId}`, {}, {}, "arrayBuffer");
        const blob = new Blob([res.data], { type: "application/pdf" });
        const objectUrl = URL.createObjectURL(blob);
        objectUrls.push(objectUrl);
        next.data[imageId].pdfImage = objectUrl;
        next.data[imageId].pdfName = res.headers.get("x-pdf-name");
      }
      if (!cancelled) setJsonData(next);
    }

    attachPdfBlobs();

    return () => {
      cancelled = true;
      objectUrls.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [data, api]);

  useEffect(() => {
    setBillIndex(null);
  }, [pdfIndex]);

  async function parseJob(jobId) {
    try {
      setPopUpView("loading");
      const billsRes = await api.get(`/jobs/${jobId}/bills`);
      const parseBody = Object.entries(billsRes.data).map(
        ([image_id, bill_ids]) => ({ image_id, bill_ids }),
      );
      const parsed = await api.post(`/jobs/${jobId}/parse`, parseBody, {
        "Idempotency-Key": uuidv4(),
      });
      responseParsed.current = parsed;
      setPopUpView("humanVerify2");
    } catch (error) {
      console.error("Failed to parse job:", error);
      alert("Failed to parse job, check console for details.");
      setPopUpView(null);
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

  /** All bills in one PDF image have classification confirmed (for PDF strip styling). */
  function isPdfFullyConfirmed(pdfName) {
    const bills = jsonData.data?.[pdfName]?.info || {};
    const ids = Object.keys(bills);
    return ids.length > 0 && ids.every((id) => bills[id]?.status === "confirmed");
  }

  function billToConfirmPayload(billId, bill) {
    return {
      bill_id: billId,
      pages: bill.pages || [0, 0],
      bill_type: bill.bill_type?.name?.toLowerCase() ?? "unknown",
    };
  }

  async function confirmCurrentBill(jobId, pdfKey, billId, bill) {
    try {
      const body = [billToConfirmPayload(billId, bill)];
      await api.patch(`/jobs/${jobId}/bills/confirm-classification`, body, {
        headers: { "Content-Type": "application/json" },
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

  const pdfEntries = jsonData.data || {};
  const pdfKeys = Object.keys(pdfEntries);
  const currentPdf = pdfKeys[pdfIndex]
    ? pdfEntries[pdfKeys[pdfIndex]]
    : {};
  const billEntries = Object.entries(currentPdf.info || {});
  const currentBill = billIndex != null ? billEntries[billIndex] : null;

  const pdfIframeSrc = buildPdfIframeSrc(
    currentPdf.pdfImage,
    currentBill?.[1]?.pages?.[0],
  );

  const parseReady = everyClassificationBillConfirmed(jsonData);
  const selectedBill = currentBill?.[1];
  const selectedBillConfirmed = selectedBill?.status === "confirmed";
  const canConfirmSelectedBill = Boolean(currentBill && !selectedBillConfirmed);

  return (
    <HumanVerifyModalPortal>
      <div className={OVERLAY}>
        <div className={SHELL}>
          <section className={`${PDF_COLUMN} ${PANEL}`}>
            {pdfIframeSrc ? (
              <iframe
                title="Classification PDF preview"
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
                      item={{ name: jsonData.data[pdfId].pdfName }}
                      index={index}
                      pdfindex={pdfIndex}
                      setPDFindex={setPdfIndex}
                      isComplete={isPdfFullyConfirmed(pdfId)}
                    />
                  </div>
                ))}
              </div>
            </section>

            <section className={`shrink-0 ${PANEL}`}>
              <h2 className={TITLE_BILLS}>Bills</h2>
              <div className={STRIP_BILLS}>
                {Object.entries(
                  Object.values(jsonData.data || {})[pdfIndex]?.info || {},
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

            <section className={`flex min-h-0 flex-1 flex-col overflow-hidden ${PANEL}`}>
              <div className={VERIFY_HEADER}>
                <h2 className={VERIFY_TITLE}>Human verification</h2>
                <button
                  type="button"
                  disabled={!canConfirmSelectedBill}
                  onClick={() => {
                    if (!canConfirmSelectedBill || !currentBill) return;
                    confirmCurrentBill(
                      jsonData.job_id,
                      pdfKeys[pdfIndex],
                      currentBill[0],
                      currentBill[1],
                    );
                  }}
                  className={`${CONFIRM_BTN} ${
                    canConfirmSelectedBill
                      ? "cursor-pointer bg-darker_foregrund text-text_color hover:opacity-90"
                      : "cursor-not-allowed opacity-50"
                  }`}
                >
                  {selectedBillConfirmed ? "Bill confirmed" : "Confirm bill"}
                </button>
              </div>

              <div className={FORM_SCROLL}>
                {currentBill ? (
                  <ClassificationEditForm
                    key={`${pdfKeys[pdfIndex]}-${currentBill[0]}`}
                    subPDFindex={billIndex}
                    pdfindex={pdfIndex}
                    updateBillTypeName={updateBillTypeName}
                    updateSplit={updateSplit}
                    name={currentBill[0]}
                    data={currentBill[1]}
                  />
                ) : (
                  <p className="text-base text-text_color/60">
                    Select a bill above to review type and page range.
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

          <button
            type="button"
            onClick={() => {
              if (parseReady) parseJob(jsonData.job_id);
            }}
            disabled={!parseReady}
            className={`${PARSE_BTN} ${
              parseReady
                ? "cursor-pointer bg-background text-black hover:opacity-90"
                : "cursor-not-allowed bg-background/50 text-black/50"
            }`}
          >
            Parse
          </button>
        </div>
      </div>
    </HumanVerifyModalPortal>
  );
}
