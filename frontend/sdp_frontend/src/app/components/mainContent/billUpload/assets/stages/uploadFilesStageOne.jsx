"use client";
import PDFListItem from "../pdfListItem";
import { useState, useMemo, useEffect } from "react";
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

  const isFormValid = Boolean(jobName && cCode);

  async function processing() {
    if (!isFormValid) return;

    setLoading(true);
    const data = await createJobFromUploadedFiles(
      cCode,
      uploadedPDFFiles,
      jobName,
    );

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
    if (!uploadedPDFFiles[pdfindex]) return null;
    return URL.createObjectURL(uploadedPDFFiles[pdfindex]);
  }, [uploadedPDFFiles, pdfindex]);

  useEffect(() => {
    return () => {
      if (pdfUrl) URL.revokeObjectURL(pdfUrl); // blob: URLs from createObjectURL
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
                  <div className="flex max-h-36 shrink-0 flex-row gap-2 overflow-x-auto rounded-xl border-2 border-darker_foregrund bg-foreground p-3 md:max-h-none md:h-full md:w-52 md:flex-col md:overflow-y-auto lg:w-56">
                    <h1 className="text-text_color mb-2 hidden text-xl font-bold md:block md:text-2xl">
                      Preview
                    </h1>
                    <div className="flex flex-row gap-2 md:flex-col md:gap-0">
                      {uploadedPDFFiles.map((item, index) => (
                        <PDFListItem
                          key={index}
                          item={item}
                          index={index}
                          pdfindex={pdfindex}
                          setPDFindex={setPDFindex}
                        />
                      ))}
                    </div>
                  </div>

                  <div className="flex min-h-[42vh] flex-1 flex-col md:min-h-0">
                    <iframe
                      src={pdfUrl ?? undefined}
                      title={uploadedPDFFiles[pdfindex]?.name}
                      className="h-full min-h-[42vh] w-full rounded-xl border-2 border-darker_foregrund bg-zinc-800 md:min-h-0"
                    />
                  </div>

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

                  <button
                    type="button"
                    aria-label="Close"
                    onClick={() => setPopUpView("")}
                    className="absolute -right-1 top-0 sm:right-0"
                  >
                    <CloseIcon className="h-10 w-10 cursor-pointer fill-white sm:h-12 sm:w-12" />
                  </button>
                </div>
              </div>,
              document.body,
            )
      )}
    </>
  );
}
