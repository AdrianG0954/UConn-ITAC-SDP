"use client";
import PdfListItem from "../cards/PdfListItem";
import { useState, useMemo, useEffect, useRef } from "react";
import { CloseIcon } from "@/svg_icons";
import ClassificationHumanVerify from "./classificationHumanVerify";
import { LoadingCircle } from "@/svg_icons";
import { motion } from "framer-motion";
import { createPortal } from "react-dom";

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

  return (
    <>
      {data !== null ? (
        <ClassificationHumanVerify
          data={data}
          setPopUpView={setPopUpView}
          api={api}
          setParsedResponse={setParsedResponse}
        />
      ) : data === null && loading === true ? (
        typeof document === "undefined"
          ? null
          : createPortal(
              <div className="fixed inset-0 z-[11000] flex items-center justify-center bg-black/50">
                <div className="flex h-[min(80dvh,32rem)] w-full max-w-lg items-center justify-center">
                  <LoadingCircle className="aspect-square w-32 stroke-background" />
                </div>
              </div>,
              document.body,
            )
      ) : (
        typeof document === "undefined"
          ? null
          : createPortal(
              <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50 p-3 sm:p-4 md:p-6">
                <div className="relative flex h-[min(92dvh,56rem)] w-full max-w-[min(98vw,92rem)] flex-col gap-3 md:h-[min(90dvh,52rem)] md:flex-row md:items-stretch md:gap-4 lg:gap-6">

                  {/* ── File list panel ── */}
                  <div className="flex max-h-36 shrink-0 flex-row gap-2 overflow-x-auto rounded-xl border-2 border-darker_foregrund bg-foreground p-3 md:max-h-none md:h-full md:w-52 md:flex-col md:overflow-y-auto lg:w-56">
                    <h1 className="text-text_color mb-2 hidden text-xl font-bold md:block md:text-2xl">
                      Preview
                    </h1>

                    <div className="flex flex-row gap-2 md:flex-col md:gap-0">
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
                            onClick={() => removeFile(index)}
                            className="absolute -right-1 -top-1 hidden h-5 w-5 items-center justify-center rounded-full bg-red-500 text-white text-xs group-hover:flex"
                          >
                            ✕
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
                    <motion.button
                      whileHover={{ scale: 1.03 }}
                      whileTap={{ scale: 0.97 }}
                      type="button"
                      onClick={() => appendInputRef.current?.click()}
                      className="mt-0 hidden md:flex shrink-0 w-full items-center justify-center gap-1 rounded-lg border-2 border-dashed border-darker_foregrund  text-sm text-text_color opacity-70 hover:opacity-100 cursor-pointer"
                    >
                      <span className="text-lg leading-none">+</span> Add PDFs
                    </motion.button>

                    <button
                      type="button"
                      onClick={() => appendInputRef.current?.click()}
                      className="md:hidden shrink-0 flex h-full min-w-[4rem] items-center justify-center rounded-lg border-2 border-dashed border-darker_foregrund text-text_color opacity-70"
                    >
                      <span className="text-2xl leading-none">+</span>
                    </button>
                  </div>

                  {/* ── PDF preview ── */}
                  <div className="flex min-h-[42vh] flex-1 flex-col md:min-h-0">
                    <iframe
                      src={pdfUrl ?? undefined}
                      title={localFiles[pdfindex]?.name}
                      className="h-full min-h-[42vh] w-full rounded-xl border-2 border-darker_foregrund bg-zinc-800 md:min-h-0"
                    />
                  </div>

                  {/* ── Form + submit ── */}
                  <div className="flex w-full shrink-0 flex-col gap-6 md:w-64 lg:w-72">
                    <div className="space-y-6 rounded-xl border-2 border-darker_foregrund bg-foreground p-4 text-start text-text_color sm:p-5">
                      <div>
                        <h1 className="text-xl text-text_color">Name:</h1>
                        <input
                          className="w-full border border-text_color rounded-lg p-2 bg-background"
                          value={jobName}
                          onChange={(e) => setJobName(e.target.value)}
                        />
                      </div>
                      <div>
                        <h1 className="text-xl text-text_color">Company ID:</h1>
                        <input
                          className="w-full border border-text_color rounded-lg p-2 bg-background"
                          value={cCode}
                          onChange={(e) => setCCode(e.target.value)}
                        />
                        <p className="mt-1 text-xs text-text_color opacity-50">
                          Must be unique per company
                        </p>
                      </div>
                    </div>

                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      className={`flex items-center justify-center h-12 w-full border-4 rounded-lg border-darker_foregrund
                        ${
                          isFormValid
                            ? "bg-foreground cursor-pointer opacity-100"
                            : "bg-foreground opacity-50 cursor-not-allowed"
                        }`}
                      onClick={processing}
                    >
                      <h1 className="text-xl text-text_color font-semibold">
                        Create Job
                      </h1>
                    </motion.button>
                  </div>

                  {/* ── Close button ── */}
                  <button
                    type="button"
                    aria-label="Close"
                    onClick={() => setPopUpView("")}
                    className="absolute top-2 right-2"
                  >
                    <CloseIcon className="h-8 w-8 cursor-pointer fill-white sm:h-10 sm:w-10" />
                  </button>

                </div>
              </div>,
              document.body,
            )
      )}
    </>
  );
}