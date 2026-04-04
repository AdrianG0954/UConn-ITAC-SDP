"use client";
import UploadIcon from "@/svg_icons";
import { useDropzone } from "react-dropzone";
import { useContext, useEffect, useMemo, useRef, useState } from "react";
import JobCard from "./assets/jobCard";
import UploadFilesStageOne from "./assets/stages/uploadFilesStageOne";
import ViewJobPDF from "./assets/stages/viewJobPDF";
import HumanVerify2 from "./assets/stages/parsedHumanVerify";
import ApiClient from "../../api_call";
import HumanVerify1Resume from "./assets/stages/classificationVerifyResume";
import HumanVerify2Resume from "./assets/stages/parsedVerifyResume";
import { LoadingCircle } from "@/svg_icons";
import { GlobalDataContext } from "@/data/globalData";
import { buildCreateJobIdempotencyKey } from "@/data/idempotencyKeys";

function normalizeUploadName(name) {
  return typeof name === "string" ? name.trim().toLowerCase() : "";
}

function formatBytes(bytes) {
  const mb = bytes / (1024 * 1024);
  return `${Number.isInteger(mb) ? mb : mb.toFixed(1)} MB`;
}

function validateUploadedPdfFiles(files, maxUploadLimit, maxPdfSize) {
  const errors = [];
  const filenameSet = new Set();

  if (files.length > maxUploadLimit) {
    errors.push(`Upload limit of ${maxUploadLimit} PDFs reached.`);
  }

  for (const file of files) {
    const normalizedName = normalizeUploadName(file?.name);

    if (!normalizedName) {
      errors.push("Each PDF must have a filename.");
      continue;
    }

    if (file?.type !== "application/pdf") {
      errors.push(`Invalid file type for ${file.name}.`);
    }

    if (filenameSet.has(normalizedName)) {
      errors.push(`Duplicate PDF found: ${file.name}.`);
    } else {
      filenameSet.add(normalizedName);
    }

    if ((file?.size ?? 0) > maxPdfSize) {
      errors.push(
        `${file.name} is too large. Maximum size is ${formatBytes(maxPdfSize)}.`,
      );
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
}

async function createJobFromUploadedFiles(api, companyCode, year, uploadedPDFFiles, jobName, userEmail) {
  if (uploadedPDFFiles.length === 0) {
    alert("No files uploaded!")
    return { status: false, "message": "No files uploaded!" }
  }

  const idempotencyKey = buildCreateJobIdempotencyKey(companyCode, userEmail);

  const formData = new FormData();
  uploadedPDFFiles.forEach((file) => formData.append("files", file));
  formData.append("company_code", companyCode);
  formData.append("year", String(Number(year)));
  formData.append("name", jobName);

  const response = await fetch(`${api.baseUrl}/jobs`, {
    method: "POST",
    headers: {
      ...api.defaultHeaders,
      "Idempotency-Key": idempotencyKey,
    },
    body: formData
  });

  if (!response.ok) {
    const text = await response.text();
    return { status: false, "message": text }
  }

  const data = await response.json();

  if (data?.job_id != null && data?.data != null && typeof data.data === "object") {
    return data;
  }

  if (data?.error) {
    return { status: false, message: data.error_message || "Job creation failed." };
  }

  return data;
}

export default function BillUploadHome() {
  const [popUpView, setPopUpView] = useState("");
  const [uploadedPDFFiles, setUploadedPDFFiles] = useState([]);
  const [jobData, setJobData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [confirmDeleteJobId, setConfirmDeleteJobId] = useState(null);

  const [parsedResponse, setParsedResponse] = useState(null);
  const [selectedJobId, setSelectedJobId] = useState(null);

  const { baseURL, defaultHeaders, maxUploadLimit, maxPdfSize, userEmail } =
    useContext(GlobalDataContext);
  const api = useMemo(
    () => new ApiClient({ baseUrl: baseURL, defaultHeaders }),
    [baseURL, defaultHeaders],
  );

  const boundCreateJobFromUploadedFiles = (companyCode, year, uploadedPDFFiles, jobName) =>
    createJobFromUploadedFiles(api, companyCode, year, uploadedPDFFiles, jobName, userEmail);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { "application/pdf": [] },
    onDrop: (acceptedFiles) => {
      const { isValid, errors } = validateUploadedPdfFiles(
        acceptedFiles,
        maxUploadLimit,
        maxPdfSize,
      );
      if (!isValid) {
        setUploadedPDFFiles([]);
        alert(errors.join("\n"));
        return;
      }

      setUploadedPDFFiles(acceptedFiles);
      if (acceptedFiles.length >= 1) setPopUpView("uploadFilesStage1");
    },
  });

  // FILTER + SORT STATE
  const [fetchParams, setFetchParams] = useState({
    filter_status: null,
    sort_by: "name",
    sort_direction: "DESC",
  });

  const updateFetchParam = (key, value) => {
    setFetchParams((prev) => ({
      ...prev,
      [key]: value || null,
    }));
  };

  const jobsQueryParams = useMemo(() => {
    const paramsObj = Object.entries(fetchParams)
      .filter(([_, v]) => v != null)
      .reduce((acc, [k, v]) => ({ ...acc, [k]: v }), {});
    if (paramsObj.sort_direction && !paramsObj.sort_by) {
      delete paramsObj.sort_direction;
    }
    return paramsObj;
  }, [fetchParams]);

  // FETCH JOB DATA (list spinner — not tied to popUpView so opening a job does not double-load)

  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;

    const fetchJobs = async () => {
      try {
        setLoading(true);

        const response = await api.get("/jobs", jobsQueryParams, { signal });

        if (!signal.aborted) {
          setJobData(Array.isArray(response) ? response : "error");
          setLoading(false);
        }
      } catch (error) {
        if (error.name === "AbortError") {
          return;
        }

        console.error("Failed to fetch jobs:", error);

        if (!signal.aborted) {
          setJobData("error");
          setLoading(false);
        }
      }
    };

    fetchJobs();

    return () => {
      controller.abort();
    };
  }, [api, jobsQueryParams, confirmDeleteJobId]);

  const prevPopUpViewRef = useRef(popUpView);

  useEffect(() => {
    const prev = prevPopUpViewRef.current;
    prevPopUpViewRef.current = popUpView;

    if (prev === "" || popUpView !== "") {
      return;
    }

    const controller = new AbortController();
    const signal = controller.signal;

    (async () => {
      try {
        const response = await api.get("/jobs", jobsQueryParams, { signal });
        if (!signal.aborted) {
          setJobData(Array.isArray(response) ? response : "error");
        }
      } catch (error) {
        if (error.name === "AbortError") {
          return;
        }
        console.error("Failed to fetch jobs:", error);
        if (!signal.aborted) {
          setJobData("error");
        }
      }
    })();

    return () => controller.abort();
  }, [popUpView, api, jobsQueryParams]);


  return (
    <div className="h-full w-full bg-background text-center flex flex-col p-8 relative">
      {/* DROPZONE */}
      <div className="h-3/6 max-h-3/6 w-full flex items-center justify-center p-8">
        <div
          {...getRootProps()}
          className="opacity-50 w-full h-full border-4 border-dashed border-darker_foregrund flex flex-col items-center justify-center text-black text-2xl select-none"
        >
          <input {...getInputProps()} />
          <UploadIcon className="h-32 w-32" />
          {isDragActive ? (
            <p className="text-black">Drop the files here...</p>
          ) : (
            <p className="text-black">Drag & drop files here, or click to select</p>
          )}
        </div>
      </div>

      {/* JOB TABLE */}
      <div className="bg-foreground border-2 border-darker_foregrund h-3/6 max-h-3/6 w-full rounded-2xl">
        {/* HEADER */}
        <div className="w-full max-h-1/6 h-1/6 rounded-t-2xl border-b-2 border-darker_foregrund flex flex-row items-center justify-center font-semibold text-xl">

          <div
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${fetchParams.sort_by === "name" ? "bg-gray-600/10 rounded-2xl" : ""
              }`}
            onClick={() => { updateFetchParam("sort_by", "name") }}>
            <h1 className="text-black">Job Name</h1>
          </div>

          <div
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${fetchParams.sort_by === "created_at" ? "bg-gray-600/10 rounded-2xl" : ""
              }`}
            onClick={() => { updateFetchParam("sort_by", "created_at") }}>
            <h1 className="text-black">Created Date</h1>
          </div>

          <div
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${fetchParams.sort_by === "updated_at" ? "bg-gray-600/10 rounded-2xl" : ""
              }`}

            onClick={() => { updateFetchParam("sort_by", "updated_at") }}>
            <h1 className="text-black">Last Updated</h1>
          </div>

          <div
            className={`h-full w-1/12 flex items-center justify-center cursor-pointer  ${fetchParams.sort_by === "year" ? "bg-gray-600/10 rounded-2xl" : ""
              }`}
            onClick={() => { updateFetchParam("sort_by", "year") }}>
            <h1 className="text-black">Job Year</h1>
          </div>

          <div
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${fetchParams.sort_by === "company_code" ? "bg-gray-600/10 rounded-2xl" : ""
              }`}

            onClick={() => { updateFetchParam("sort_by", "company_code") }}>
            <h1 className="text-black">Company ID</h1>
          </div>

          <div className="relative w-1/12 ">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none text-black ">
              Status ⌄
            </span>

            <select
              value={fetchParams.filter_status || ""}
              onChange={(e) => updateFetchParam("filter_status", e.target.value)}
              className="border p-2 rounded w-full text-transparent cursor-pointer"
            >
              <option value="">All Status</option>
              <option value="classifying">Classifying</option>
              <option value="classified">Classified</option>
              <option value="parsing">Parsing</option>
              <option value="parsed">parsed</option>
              <option value="complete">Complete</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          <button
            onClick={() =>
              setFetchParams((prev) => ({
                ...prev,
                sort_direction:
                  prev.sort_direction === "DESC" ? "ASC" : "DESC",
                // Ensure sort_by is set; optionally default to first column
                sort_by: prev.sort_by || "created_at",
              }))
            }
            disabled={!fetchParams.sort_by} // can't toggle if no sort_by
            className="rounded w-1/12 text-sm text-black bg-gray-600/20 cursor-pointer"
          >
            Sort: {fetchParams.sort_direction || "DESC"}
          </button>

        </div>

        {/* JOB LIST */}
        <div className=" bg-background max-h-5/6 h-5/6 rounded-b-2xl p-4 overflow-y-scroll space-y-8">

          {

            jobData === "error" && loading !== true ? (
              <h1 className="text-text_color font-bold">Error fetching jobs</h1>
            )


              :

              jobData && jobData.length >= 0 && loading !== true ? (
                jobData.map((job, index) => (
                  <JobCard
                    setConfirmDeleteJobId={setConfirmDeleteJobId}
                    confirmDeleteJobId={confirmDeleteJobId}
                    setParsedResponse={setParsedResponse}
                    api={api}
                    key={job.job_id}
                    data={job}
                    setPopUpView={setPopUpView}
                    setSelectedJobId={setSelectedJobId}
                  />
                ))
              ) : (

                <div className="h-11/12 w-full flex items-center justify-center flex-row space-x-12 relative ">

                  <LoadingCircle className="aspect-square w-32 stroke-background">
                  </LoadingCircle>

                </div>

              )}

        </div>
      </div>

      {/* POPUPS */}
      {popUpView === "uploadFilesStage1" && (
        <UploadFilesStageOne
          api={api}
          setParsedResponse={setParsedResponse}
          createJobFromUploadedFiles={boundCreateJobFromUploadedFiles}
          uploadedPDFFiles={uploadedPDFFiles}
          setPopUpView={setPopUpView}
        />
      )}
      {popUpView === "viewJobPDF" && (
        <ViewJobPDF
          uploadedPDFFiles={uploadedPDFFiles}
          setPopUpView={setPopUpView}
        />
      )}
      {popUpView === "humanVerify2" && (
        <HumanVerify2
          uploadedPDFFiles={uploadedPDFFiles}
          setPopUpView={setPopUpView}
          api={api}
          data={parsedResponse}
        />
      )}

      {popUpView === "humanVerify1Resume" && (
        <HumanVerify1Resume
          setParsedResponse={setParsedResponse}
          setPopUpView={setPopUpView}
          api={api}
          jobId={selectedJobId}
        />
      )}

      {popUpView === "humanVerify2Resume" && (
        <HumanVerify2Resume
          setPopUpView={setPopUpView}
          api={api}
          jobId={selectedJobId}
        />
      )}

      {popUpView === "loading" && (
        <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
          <div className="h-11/12 w-3/4 flex items-center justify-center flex-row space-x-12 relative">

            <LoadingCircle className="aspect-square w-32 stroke-background">
            </LoadingCircle>

          </div>
        </div>
      )}
    </div>
  );
}