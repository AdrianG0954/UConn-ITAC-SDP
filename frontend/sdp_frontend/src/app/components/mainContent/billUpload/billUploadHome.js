"use client";
import UploadIcon from "@/svg_icons";
import { useDropzone } from "react-dropzone";
import { useEffect, useState, useRef } from "react";
import JobCard from "./assets/jobCard";
import UploadFilesStageOne from "./assets/stages/uploadFilesStageOne";
import ViewJobPDF from "./assets/stages/viewJobPDF";
import HumanVerify2 from "./assets/stages/humanVerify2";
import ApiClient from "../../api_call";
import HumanVerify1Resume from "./assets/stages/humanVerify1Resume";
import HumanVerify2Resume from "./assets/stages/humanVerify2Resume";
import { LoadingCircle } from "@/svg_icons";

const api = new ApiClient({
  baseUrl: "http://localhost:8080",
  defaultHeaders: {
    Authorization: "Bearer token_here",
  },
});

async function createJobFromUploadedFiles(companyCode, year, uploadedPDFFiles, jobName) {
  if (uploadedPDFFiles.length === 0) {
    console.warn("No files uploaded!");
    return;
  }

  const formData = new FormData();
  uploadedPDFFiles.forEach((file) => formData.append("files", file));
  formData.append("company_code", companyCode);
  formData.append("year", year);
  formData.append("name", jobName);

  const response = await fetch(`${api.baseUrl}/jobs`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API Error ${response.status}: ${text}`);
  }

  const data = await response.json();

  return data;
}

export default function BillUploadHome() {
  const [popUpView, setPopUpView] = useState("");
  const [uploadedPDFFiles, setUploadedPDFFiles] = useState([]);
  const [jobData, setJobData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showConfirm, setShowConfirm] = useState(false);

  const responseParsed = useRef(null)
  const selectedJob = useRef(null)

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { "application/pdf": [] },
    onDrop: (acceptedFiles) => {
      setUploadedPDFFiles(acceptedFiles);
      if (acceptedFiles.length >= 1) setPopUpView("uploadFilesStage1");
    },
  });

  // FILTER + SORT STATE
  const [fetchParams, setFetchParams] = useState({
    filter_status: null,
    sort_by: "created_at",
    sort_direction: "DESC",
  });

  const updateFetchParam = (key, value) => {
    setFetchParams((prev) => ({
      ...prev,
      [key]: value || null,
    }));
  };

  // FETCH JOB DATA
  useEffect(() => {
    const fetchJobs = async () => {
      try {
        // Remove nulls
        setLoading(true)
        const paramsObj = Object.entries(fetchParams)
          .filter(([_, v]) => v != null)
          .reduce((acc, [k, v]) => ({ ...acc, [k]: v }), {});

        // Enforce backend rule: sort_direction only if sort_by is set
        if (paramsObj.sort_direction && !paramsObj.sort_by) {
          delete paramsObj.sort_direction;
        }

        const params = new URLSearchParams(paramsObj);
        const url = `/jobs/00000000-0000-0000-0000-000000000002?${params.toString()}`;

        const response = await api.get(url);
        
        // Normalize: always an array
        setJobData(Array.isArray(response) ? response : [response]);
        setLoading(false)
      } catch (error) {
        console.error("Failed to fetch jobs:", error);
      }
    };

    fetchJobs();
  }, [popUpView, fetchParams, showConfirm]);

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
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${
              fetchParams.sort_by === "name" ? "bg-gray-600/10 rounded-2xl" : ""
            }`}
            onClick={() => {updateFetchParam("sort_by", "name")}}>
            <h1 className="text-black">Job Name</h1>
          </div>

          <div 
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${
              fetchParams.sort_by === "created_at" ? "bg-gray-600/10 rounded-2xl" : ""
            }`}
            onClick={() => {updateFetchParam("sort_by", "created_at")}}>
            <h1 className="text-black">Created Date</h1>
          </div>

          <div 
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${
              fetchParams.sort_by === "updated_at" ? "bg-gray-600/10 rounded-2xl" : ""
            }`}          
            
            onClick={() => {updateFetchParam("sort_by", "updated_at")}}>
            <h1 className="text-black">Last Updated</h1>
          </div>

          <div 
            className={`h-full w-1/12 flex items-center justify-center cursor-pointer  ${
              fetchParams.sort_by === "year" ? "bg-gray-600/10 rounded-2xl" : ""
            }`}          
            onClick={() => {updateFetchParam("sort_by", "year")}}>
            <h1 className="text-black">Job Year</h1>
          </div>

          <div           
            className={`h-full w-2/12 flex items-center justify-center cursor-pointer ${
              fetchParams.sort_by === "company_code" ? "bg-gray-600/10 rounded-2xl" : ""
            }`}
                    
            onClick={() => {updateFetchParam("sort_by", "company_code")}}>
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
          
          {jobData && jobData.length >= 0 && loading !== true ? (
            jobData.map((job, index) => (
              <JobCard
                setShowConfirm={setShowConfirm}
                showConfirm={showConfirm}
                responseParsed={responseParsed}
                api={api}
                key={index}
                data={job}
                setPopUpView={setPopUpView}
                stage={"4"}
                selectedJob={selectedJob}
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
          responseParsed={responseParsed}
          createJobFromUploadedFiles={createJobFromUploadedFiles}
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
          data={responseParsed.current}
        />
      )}

      {popUpView === "humanVerify1Resume" && (
        <HumanVerify1Resume
          responseParsed={responseParsed}
          setPopUpView={setPopUpView}
          api={api}
          jobId={selectedJob}
        />
      )}

      {popUpView === "humanVerify2Resume" && (
        <HumanVerify2Resume
          responseParsed={responseParsed}
          setPopUpView={setPopUpView}
          api={api}
          jobId={selectedJob}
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