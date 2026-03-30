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
  responseParsed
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
      setLoading(false)
      alert(data.message)
      setPopUpView("")
    }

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
          responseParsed={responseParsed}
        />
      ) : data === null && loading === true ? (
        <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
          <div className="h-11/12 w-3/4 flex items-center justify-center">
            <LoadingCircle className="aspect-square w-32 stroke-background" />
          </div>
        </div>
      ) : (
        <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
          <div className="h-11/12 w-3/4 flex flex-row space-x-12 relative">
            
            {/* LEFT PANEL */}
            <div className="h-full w-2/8 bg-foreground border-4 rounded-lg border-darker_foregrund p-2">
              <h1 className="text-text_color text-2xl mb-2">Preview</h1>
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

            {/* PDF VIEWER */}
            <iframe
              src={pdfUrl}
              title={uploadedPDFFiles[pdfindex]?.name}
              className="h-full w-4/6 bg-blue-400"
            />

            {/* RIGHT PANEL */}
            <div className="h-full w-1/6 space-y-8">

              <div className="bg-foreground border-4 rounded-lg border-darker_foregrund p-4 space-y-6 text-text_color text-start">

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

            {/* CLOSE BUTTON */}
            <button onClick={() => setPopUpView("")}>
              <CloseIcon className="absolute h-12 w-12 top-0 -right-4 cursor-pointer fill-white" />
            </button>
          </div>
        </div>
      )}
    </>
  );
}