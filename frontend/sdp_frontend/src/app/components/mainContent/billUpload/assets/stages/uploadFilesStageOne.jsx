"use client";
import PDFListItem from "../pdfListItem";
import { useState, useMemo, useEffect } from "react";
import { CloseIcon } from "@/svg_icons";
import ClassificationHumanVerify from "./classificationHumanVerify";
import { LoadingCircle } from "@/svg_icons";
import { motion } from "framer-motion";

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
  const [inputYear, setInputYear] = useState("");
  const [cCode, setCCode] = useState("");
  const [jobName, setJobName] = useState("");

  // =========================
  // ✅ YEAR VALIDATION
  // =========================
  const yearNumber = Number(inputYear);

  const isYearValid =
    inputYear !== "" &&
    !isNaN(yearNumber) &&
    yearNumber >= 1900 &&
    yearNumber <= 2100;

  const isFormValid = jobName && cCode && isYearValid;

  // =========================
  // ✅ PROCESSING
  // =========================
  async function proccesing() {
    if (!isFormValid) return;

    setLoading(true);
    const data = await createJobFromUploadedFiles(
      cCode,
      yearNumber, // send as number
      uploadedPDFFiles,
      jobName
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

  // =========================
  // ✅ PDF URL (NO RE-RENDER FLICKER)
  // =========================
  const pdfUrl = useMemo(() => {
    if (!uploadedPDFFiles[pdfindex]) return null;
    return URL.createObjectURL(uploadedPDFFiles[pdfindex]);
  }, [uploadedPDFFiles, pdfindex]);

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
        <div className="absolute left-1/2 top-1/2 z-40 flex h-full w-full -translate-x-1/2 -translate-y-1/2 items-center justify-center bg-black/50">
          <div className="flex h-[min(80dvh,32rem)] w-full max-w-lg items-center justify-center">
            <LoadingCircle className="aspect-square w-32 stroke-background" />
          </div>
        </div>
      ) : (
        <div className="absolute left-1/2 top-1/2 z-40 flex h-full w-full -translate-x-1/2 -translate-y-1/2 items-center justify-center bg-black/50 p-3 sm:p-4 md:p-6">
          <div className="relative flex h-[min(92dvh,56rem)] w-full max-w-[min(98vw,92rem)] flex-col gap-3 md:h-[min(90dvh,52rem)] md:flex-row md:items-stretch md:gap-4 lg:gap-6">
            {/* File list — fixed width; PDF column gets all remaining space */}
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

            {/* PDF viewer — flex-1 so it dominates the row (replaces invalid w-4/6) */}
            <div className="flex min-h-[42vh] flex-1 flex-col md:min-h-0">
              <iframe
                src={pdfUrl ?? undefined}
                title={uploadedPDFFiles[pdfindex]?.name}
                className="h-full min-h-[42vh] w-full rounded-xl border-2 border-darker_foregrund bg-zinc-800 md:min-h-0"
              />
            </div>

            {/* Job form */}
            <div className="flex w-full shrink-0 flex-col gap-6 md:w-64 lg:w-72">
              <div className="space-y-6 rounded-xl border-2 border-darker_foregrund bg-foreground p-4 text-start text-text_color sm:p-5">

                {/* NAME */}
                <div>
                  <h1 className="text-xl text-text_color">Name:</h1>
                  <input
                    className="w-full border border-text_color rounded-lg p-2 bg-background"
                    value={jobName}
                    onChange={(e) => setJobName(e.target.value)}
                  />
                </div>

                {/* YEAR */}
                <div>
                  <h1 className="text-xl text-text_color">Year:</h1>
                  <input
                    type="number"
                    min="1900"
                    max="2100"
                    className={`w-full border rounded-lg p-2 bg-background
                      ${
                        inputYear && !isYearValid
                          ? "border-red-500 bg-red-100"
                          : "border-text_color"
                      }`}
                    value={inputYear}
                    onChange={(e) => setInputYear(e.target.value)}
                  />

                  {inputYear && !isYearValid && (
                    <p className="text-red-500 text-xs mt-1">
                      Enter a valid year (1900-2100)
                    </p>
                  )}
                </div>

                {/* COMPANY CODE */}
                <div>
                  <h1 className="text-xl text-text_color">Company ID:</h1>
                  <input
                    className="w-full border border-text_color rounded-lg p-2 bg-background"
                    value={cCode}
                    onChange={(e) => setCCode(e.target.value)}
                  />
                </div>

              </div>

              {/* CREATE BUTTON */}
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className={`flex items-center justify-center h-12 w-full border-4 rounded-lg border-darker_foregrund
                  ${
                    isFormValid
                      ? "bg-foreground cursor-pointer opacity-100"
                      : "bg-foreground opacity-50 cursor-not-allowed"
                  }`}
                onClick={proccesing}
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
        </div>
      )}
    </>
  );
}
