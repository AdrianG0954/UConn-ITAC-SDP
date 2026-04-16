"use client";

import PdfListItem from "../cards/PdfListItem";
import { useState, useMemo, useEffect, useRef } from "react";
import { CloseIcon, LoadingCircle } from "@/svg_icons";
import ClassificationHumanVerify from "./classificationHumanVerify";
import HumanVerifyModalPortal from "../modals/HumanVerifyModalPortal";
import HumanVerifyThreeColumnLayout from "../verify/HumanVerifyThreeColumnLayout";
import { createPortal } from "react-dom";
import { TrashIcon } from "@heroicons/react/24/solid";

export default function UploadFilesStageOne({
  uploadedPDFFiles,
  setPopUpView,
  createJobFromUploadedFiles,
  api,
  setParsedResponse,
}) {
  const [pdfindex, setPDFindex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [cCode, setCCode] = useState("");
  const [jobName, setJobName] = useState("");
  const [localFiles, setLocalFiles] = useState(uploadedPDFFiles);
  const [deletePdfIndex, setDeletePdfIndex] = useState(null);
  const appendInputRef = useRef(null);

  const isFormValid = Boolean(jobName && cCode);

  function handleAppendFiles(e) {
    const newFiles = Array.from(e.target.files).filter(
      (f) => f.type === "application/pdf",
    );
    if (!newFiles.length) return;

    setLocalFiles((prev) => {
      const existing = new Set(prev.map((f) => `${f.name}-${f.size}`));
      const unique = newFiles.filter(
        (f) => !existing.has(`${f.name}-${f.size}`),
      );
      return [...prev, ...unique];
    });

    e.target.value = "";
  }

  function removeFile(index) {
    setLocalFiles((prev) => {
      const next = prev.filter((_, i) => i !== index);
      if (pdfindex >= next.length) setPDFindex(Math.max(0, next.length - 1));
      return next;
    });
  }

  async function processing() {
    if (!isFormValid) return;

    setLoading(true);
    const data = await createJobFromUploadedFiles(cCode, localFiles, jobName);

    if (data.status === false) {
      setLoading(false);
      alert(data.message);
      setPopUpView("");
      return;
    }

    setLoading(false);
    setData(data);
  }

  const pdfUrl = useMemo(() => {
    if (!localFiles[pdfindex]) return null;
    return URL.createObjectURL(localFiles[pdfindex]);
  }, [localFiles, pdfindex]);

  useEffect(() => {
    return () => {
      if (pdfUrl) URL.revokeObjectURL(pdfUrl);
    };
  }, [pdfUrl]);

  // 👉 Move to Classification step
  if (data !== null) {
    return (
      <ClassificationHumanVerify
        data={data}
        setPopUpView={setPopUpView}
        api={api}
        setParsedResponse={setParsedResponse}
      />
    );
  }

  // 👉 Loading screen
  if (loading) {
    return (


      createPortal(
              <div className="fixed inset-0 z-[11000] flex items-center justify-center bg-black/50">
                <div className="flex h-[min(80dvh,32rem)] w-full max-w-lg items-center justify-center">
                  <LoadingCircle className="aspect-square w-32 stroke-background" />
                </div>
              </div>,
              document.body,
            )




    );
  }

  function confirmRemovePdf() {
    if (deletePdfIndex === null) return;
    removeFile(deletePdfIndex);
    setDeletePdfIndex(null);
  }

  return (
    <HumanVerifyModalPortal>
      <>
      <HumanVerifyThreeColumnLayout
        sidebar={
          <>
            <h2 className="mb-3 text-xl font-semibold text-text_color md:text-2xl">PDFs</h2>

            <div className="flex flex-col gap-2 overflow-y-auto pr-1">
              {localFiles.map((item, index) => (
                <div key={index} className="group relative">
                  <PdfListItem
                    item={item}
                    index={index}
                    pdfindex={pdfindex}
                    setPDFindex={setPDFindex}
                  />

                  <button
                    type="button"
                    aria-label={`Remove ${item.name}`}
                    onClick={() => setDeletePdfIndex(index)}
                    className="absolute right-2 top-2 cursor-pointer rounded-md p-1 text-red-400 hover:bg-red-500/10 hover:text-red-300"
                  >
                    <TrashIcon className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <input
              ref={appendInputRef}
              type="file"
              accept="application/pdf"
              multiple
              className="hidden"
              onChange={handleAppendFiles}
            />

            <button
              onClick={() => appendInputRef.current?.click()}
              className="mt-3 w-full rounded-xl border-2 border-dashed border-darker_foregrund px-4 py-2 text-sm text-black cursor-pointer"
            >
              + Add PDFs
            </button>
          </>
        }
        pdf={
          pdfUrl ? (
            <iframe
              src={pdfUrl}
              title={localFiles[pdfindex]?.name}
              className="h-full w-full rounded-xl bg-zinc-900/80"
            />
          ) : (
            <div className="flex h-full items-center justify-center text-black/60">
              No PDF selected
            </div>
          )
        }
        rightPanel={
          <div className="text-black">
            {/* HEADER */}
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-text_color md:text-2xl">
                Create Job
              </h2>
              <button onClick={() => setPopUpView("")}>
                <CloseIcon className="h-8 w-8 fill-black sm:h-9 sm:w-9" />
              </button>
            </div>

            {/* FORM */}
            <div className="flex flex-col gap-5">
              <div>
                <label className="text-sm text-black">Job Name</label>
                <input
                  className="mt-1 w-full rounded border border-zinc-400 bg-white px-3 py-2 text-black"
                  value={jobName}
                  onChange={(e) => setJobName(e.target.value)}
                />
              </div>

              <div>
                <label className="text-sm text-black">Company ID</label>
                <input
                  className="mt-1 w-full rounded border border-zinc-400 bg-white px-3 py-2 text-black"
                  value={cCode}
                  onChange={(e) => setCCode(e.target.value)}
                />
                <p className="mt-1 text-xs text-black/70">
                  Must be unique per company
                </p>
              </div>
            </div>

            {/* SUBMIT */}
            <button
              onClick={processing}
              disabled={!isFormValid}
              className={[
                "mt-6 w-full rounded-xl px-6 py-3 text-sm font-bold shadow-lg ",
                isFormValid
                  ? "bg-background text-black hover:opacity-90 cursor-pointer"
                  : "bg-background/50 text-black/50 cursor-not-allowed",
              ].join(" ")}
            >
              Create Job
            </button>
          </div>
        }
      />

      {deletePdfIndex !== null && (
        <div className="fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-sm rounded-xl bg-white p-6 text-black shadow-lg">
            <div className="mb-4 flex items-center gap-3">
              <TrashIcon className="h-8 w-8 text-red-600" />
              <h3 className="text-lg font-semibold">Delete PDF?</h3>
            </div>
            <p className="mb-6 text-sm">
              This PDF will be removed from your upload list and will need to be
              added again if deleted by mistake.
            </p>
            <div className="flex items-center justify-between gap-3">
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2"
                onClick={() => setDeletePdfIndex(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cursor-pointer rounded-md bg-red-600 px-4 py-2 text-white hover:bg-red-700"
                onClick={confirmRemovePdf}
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
      </>
    </HumanVerifyModalPortal>
  );
}