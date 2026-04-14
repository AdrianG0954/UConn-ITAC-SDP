"use client";

/**
 * Bill upload landing: dropzone → create job → human-verify modals; job table with filters/sort and refresh after delete/rename.
 */

import UploadIcon from "@/svg_icons";
import { useDropzone } from "react-dropzone";
import {
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import JobCard from "./assets/cards/JobCard";
import UploadFilesStageOne from "./assets/stages/uploadFilesStageOne";
import ViewJobPDF from "./assets/stages/viewJobPDF";
import HumanVerify2 from "./assets/stages/parsedHumanVerify";
import ApiClient from "../../apiClient";
import HumanVerify1Resume from "./assets/stages/classificationVerifyResume";
import HumanVerify2Resume from "./assets/stages/parsedVerifyResume";
import AnalyzedVerifyResume from "./assets/stages/analyzedVerifyResume";
import { LoadingCircle } from "@/svg_icons";
import { LoadingCircle2 } from "@/svg_icons";


import { GlobalDataContext } from "@/data/globalData";
import { buildCreateJobIdempotencyKey } from "@/data/idempotencyKeys";

const JOB_STATUS_FILTER_OPTIONS = [
  { value: "", label: "All" },
  { value: "classified", label: "Classified" },
  { value: "parsed", label: "Parsed" },
  { value: "analyzed", label: "Analyzed" },
  { value: "failed", label: "Failed" },
];

const JOB_STATUS_FILTER_ALLOWED = new Set(
  JOB_STATUS_FILTER_OPTIONS.filter((o) => o.value).map((o) => o.value),
);

const STATUS_SELECT_CHEVRON_BG =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='%23000E2F' stroke-width='2'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' d='m6 9 6 6 6-6'/%3E%3C/svg%3E\")";

function sortHeaderCellClass(isActive) {
  return `col-span-2 flex h-full cursor-pointer items-center justify-center text-center${
    isActive ? " rounded-2xl bg-gray-600/10" : ""
  }`;
}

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

async function createJobFromUploadedFiles(
  api,
  companyCode,
  uploadedPDFFiles,
  jobName,
  userEmail,
) {
  if (uploadedPDFFiles.length === 0) {
    alert("No files uploaded!");
    return { status: false, message: "No files uploaded!" };
  }

  const idempotencyKey = buildCreateJobIdempotencyKey(companyCode, userEmail);

  const formData = new FormData();
  uploadedPDFFiles.forEach((file) => formData.append("files", file));
  formData.append("company_code", companyCode);
  formData.append("name", jobName);

  const response = await fetch(`${api.baseUrl}/jobs`, {
    method: "POST",
    headers: {
      ...api.defaultHeaders,
      "Idempotency-Key": idempotencyKey,
    },
    body: formData,
  });

  if (!response.ok) {
    const text = await response.text();
    return { status: false, message: text };
  }

  const data = await response.json();

  if (
    data?.job_id != null &&
    data?.data != null &&
    typeof data.data === "object"
  ) {
    return data;
  }

  if (data?.error) {
    return {
      status: false,
      message: data.error_message || "Job creation failed.",
    };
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

  const boundCreateJobFromUploadedFiles = (
    companyCode,
    uploadedPDFFiles,
    jobName,
  ) =>
    createJobFromUploadedFiles(
      api,
      companyCode,
      uploadedPDFFiles,
      jobName,
      userEmail,
    );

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

  const [fetchParams, setFetchParams] = useState({
    filter_status: null,
    sort_by: "name",
    sort_direction: "DESC",
  });

  const updateFetchParam = (key, value) => {
    setFetchParams((prev) => {
      let v = value || null;
      if (key === "filter_status" && v && !JOB_STATUS_FILTER_ALLOWED.has(v)) {
        v = null;
      }
      return { ...prev, [key]: v };
    });
  };

  const jobsQueryParams = useMemo(() => {
    const raw = { ...fetchParams };
    if (
      raw.filter_status &&
      !JOB_STATUS_FILTER_ALLOWED.has(raw.filter_status)
    ) {
      raw.filter_status = null;
    }
    const paramsObj = Object.entries(raw)
      .filter(([, v]) => v != null)
      .reduce((acc, [k, v]) => ({ ...acc, [k]: v }), {});
    if (paramsObj.sort_direction && !paramsObj.sort_by) {
      delete paramsObj.sort_direction;
    }
    return paramsObj;
  }, [fetchParams]);

  const statusSelectValue = useMemo(() => {
    const v = fetchParams.filter_status;
    if (!v) return "";
    return JOB_STATUS_FILTER_ALLOWED.has(v) ? v : "";
  }, [fetchParams.filter_status]);

  /** Updates table data with current filters; no full-page loading state (used after rename). */
  const refreshJobList = useCallback(async () => {
    try {
      const response = await api.get("/jobs", jobsQueryParams);
      if (Array.isArray(response)) {
        setJobData(response);
      }
    } catch (error) {
      console.error("Failed to refresh jobs:", error);
    }
  }, [api, jobsQueryParams]);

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
    const wasModalOpen = prevPopUpViewRef.current !== "";
    prevPopUpViewRef.current = popUpView;
    if (!wasModalOpen || popUpView !== "") {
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

  const isFetchingJobList = loading;
  const isBlockingJobAction = popUpView === "loading";
  const jobListControlsLocked = isFetchingJobList || isBlockingJobAction;

  return (
    <div className="relative flex h-full w-full flex-col bg-background p-8 text-center">
      <div className="flex h-3/6 max-h-3/6 w-full items-center justify-center p-8">
        <div
          {...getRootProps()}
          className="opacity-50 w-full h-full border-4 border-dashed border-darker_foregrund flex flex-col items-center justify-center text-black text-2xl select-none"
        >
          <input {...getInputProps()} />
          <UploadIcon className="h-32 w-32" />
          {isDragActive ? (
            <p className="text-black">Drop the files here...</p>
          ) : (
            <p className="text-black">
              Drag & drop files here, or click to select
            </p>
          )}
        </div>
      </div>

      <div className="relative flex h-3/6 max-h-3/6 min-h-0 w-full flex-col overflow-hidden rounded-2xl border-2 border-darker_foregrund bg-foreground">
        <div className="min-h-0 flex-1 overflow-y-auto bg-background">
          <div className="sticky top-0 z-10 grid min-h-[3.5rem] w-full grid-cols-12 items-center gap-x-2 border-b-2 border-darker_foregrund bg-foreground px-4 py-2 text-xl font-semibold shadow-sm">
            <div
              className={sortHeaderCellClass(fetchParams.sort_by === "name")}
              onClick={() => updateFetchParam("sort_by", "name")}
            >
              <h1 className="text-black">Job Name</h1>
            </div>
            <div
              className={sortHeaderCellClass(
                fetchParams.sort_by === "created_at",
              )}
              onClick={() => updateFetchParam("sort_by", "created_at")}
            >
              <h1 className="text-black">Created Date</h1>
            </div>
            <div
              className={sortHeaderCellClass(
                fetchParams.sort_by === "updated_at",
              )}
              onClick={() => updateFetchParam("sort_by", "updated_at")}
            >
              <h1 className="text-black">Last Updated</h1>
            </div>
            <div
              className={sortHeaderCellClass(
                fetchParams.sort_by === "company_code",
              )}
              onClick={() => updateFetchParam("sort_by", "company_code")}
            >
              <h1 className="text-black">Company ID</h1>
            </div>
            <div className="col-span-2 flex w-full min-w-0 flex-row items-center gap-2 px-1">
              <label
                htmlFor="job-status-filter"
                className="shrink-0 whitespace-nowrap text-black leading-tight"
              >
                Status
              </label>
              <select
                id="job-status-filter"
                value={statusSelectValue}
                disabled={jobListControlsLocked}
                onChange={(e) =>
                  updateFetchParam("filter_status", e.target.value)
                }
                style={{ backgroundImage: STATUS_SELECT_CHEVRON_BG }}
                className="min-w-0 flex-1 cursor-pointer appearance-none rounded-xl border-2 border-darker_foregrund bg-background bg-size-[1.25rem] bg-position-[right_0.5rem_center] bg-no-repeat py-2 pl-2 pr-9 text-left text-sm font-semibold text-black shadow-sm transition duration-150 hover:border-text_color/35 hover:shadow-md focus-visible:border-uconnBlue focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-uconnBlue/30 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {JOB_STATUS_FILTER_OPTIONS.map(({ value, label }) => (
                  <option key={value || "all"} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              onClick={() =>
                setFetchParams((prev) => ({
                  ...prev,
                  sort_direction:
                    prev.sort_direction === "DESC" ? "ASC" : "DESC",
                  sort_by: prev.sort_by || "created_at",
                }))
              }
              disabled={!fetchParams.sort_by || jobListControlsLocked}
              className="col-span-2 cursor-pointer rounded bg-gray-600/20 px-1 py-2 text-center text-sm text-black disabled:cursor-not-allowed disabled:opacity-50"
            >
              Sort: {fetchParams.sort_direction || "DESC"}
            </button>
          </div>

          <div className="space-y-4 px-4 pb-4 pt-2">
            {jobData === "error" && loading !== true ? (
              <h1 className="font-bold text-text_color">Error fetching jobs</h1>
            ) : jobData && jobData.length >= 0 && loading !== true ? (
              jobData.map((job) => (
                <JobCard
                  setConfirmDeleteJobId={setConfirmDeleteJobId}
                  confirmDeleteJobId={confirmDeleteJobId}
                  api={api}
                  key={job.job_id}
                  data={job}
                  setPopUpView={setPopUpView}
                  setSelectedJobId={setSelectedJobId}
                  refreshJobList={refreshJobList}
                />
              ))
            ) : (
              <div className="relative flex h-11/12 w-full flex-row items-center justify-center space-x-12">
                <LoadingCircle2 className="aspect-square w-32 stroke-background" />
              </div>
            )}
          </div>
        </div>
        {isFetchingJobList && (
          <div className="absolute inset-0 z-20 bg-foreground/55" aria-hidden />
        )}
      </div>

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

      {popUpView === "analyzedResume" && (
          <AnalyzedVerifyResume
            setPopUpView={setPopUpView}
            api={api}
            jobId={selectedJobId}
          />
        )}
        
        {isBlockingJobAction &&
          (typeof document === "undefined"
            ? null
            : createPortal(
                <div
                  className="fixed inset-0 z-[11000] flex items-center justify-center bg-black/50"
                  role="status"
                  aria-busy="true"
                  aria-label="Loading"
                >
                  <LoadingCircle className="aspect-square w-32 stroke-background" />
                </div>,
                document.body,
              ))}
    </div>
  );
}
