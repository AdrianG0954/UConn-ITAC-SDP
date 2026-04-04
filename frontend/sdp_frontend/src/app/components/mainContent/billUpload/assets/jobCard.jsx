"use client";
import { useContext } from "react";
import { TrashIcon } from "@heroicons/react/24/solid";
import { GlobalDataContext } from "@/data/globalData";
import { buildParseIdempotencyKey } from "@/data/idempotencyKeys";

export default function JobCard({
  setPopUpView,
  data,
  api,
  setParsedResponse,
  setSelectedJobId,
  setConfirmDeleteJobId,
  confirmDeleteJobId,
}) {
  const { userEmail } = useContext(GlobalDataContext);

  async function determineFailedJobResumeView(jobId) {
    const groupedBills = (await api.get(`/jobs/${jobId}/bills`)).data || {};
    const billIds = Object.values(groupedBills).flat();

    if (billIds.length === 0) return "humanVerify1Resume";

    const billRecords = await Promise.all(
      billIds.map((billId) => api.get(`/bill/${billId}`)),
    );

    const hasParsedOutput = billRecords.some(
      (bill) =>
        Object.keys(bill?.parsed_bill || {}).length > 0 ||
        Boolean(bill?.error_message) ||
        bill?.status === "failed",
    );

    return hasParsedOutput ? "humanVerify2Resume" : "humanVerify1Resume";
  }

  async function parseJob(jobId) {
    try {
      setPopUpView("loading");
      const billsUrl = `/jobs/${jobId}/bills`;
      const response = await api.get(billsUrl);
      const result = Object.entries(response.data)
        .filter(([, bill_ids]) => bill_ids.length > 0)
        .map(([image_id, bill_ids]) => ({ image_id, bill_ids }));

      const responseParsedData = await api.post(`/jobs/${jobId}/parse`, result, {
        "Idempotency-Key": buildParseIdempotencyKey(jobId, userEmail),
      });
      setParsedResponse(responseParsedData);
      setPopUpView("humanVerify2");
    } catch (error) {
      console.error("Failed to parse job:", error);
      alert("Failed to parse job, check console for details.");
      setPopUpView(null);
    }
  }

  async function deleteJob(jobId) {
    try {
      setPopUpView("loading");
      await api.delete(`/jobs/${jobId}`);
      setPopUpView("");
    } catch (error) {
      console.error("Failed to delete job:", error);
      alert("Failed to delete job, check console for details.");
      setPopUpView(null);
    }
  }


  async function progress() {
    try {
      if (data.status === "classified") {
        setSelectedJobId(data.job_id);
        setPopUpView("humanVerify1Resume");
        return;
      }

      if (data.status === "parsed") {
        setSelectedJobId(data.job_id);
        setPopUpView("humanVerify2Resume");
        return;
      }

      if (data.status === "failed") {
        setSelectedJobId(data.job_id);
        setPopUpView("loading");
        const resumeView = await determineFailedJobResumeView(data.job_id);
        setPopUpView(resumeView);
        return;
      }
    } catch (error) {
      console.error("Failed to open job:", error);
      alert("Failed to open job, check console for details.");
      setPopUpView("");
    }
  }



  
  return (

        <div className="border-2 border-darker_foregrund w-full h-24 rounded-lg flex items-center relative cursor-pointer hover:shadow-lg" onClick={() => progress()} >

              {confirmDeleteJobId === data.job_id && (
                <div className="fixed inset-0 flex items-center justify-center bg-black/20 bg-opacity-50 z-50 text-black"   onClick={(e) => e.stopPropagation()} >
                  <div className="bg-white p-6 rounded-xl shadow-lg w-80 text-center">
                    <p className="mb-6 text-sm">Are you sure you want to delete this job?</p>
                    <h2 className="text-lg font-bold mb-4">Job Name: {data.name}</h2>

                    <div className="flex justify-between">
                      <button
                        className="px-4 py-2 bg-gray-300 rounded cursor-pointer"
                        onClick={() => setConfirmDeleteJobId(null)}
                      >
                        Cancel
                      </button>

                      <button
                        className="px-4 py-2 bg-red-600 text-white rounded cursor-pointer z-10"
                        onClick={() => {
                          deleteJob(data.job_id); // your API call
                          setConfirmDeleteJobId(null);
                        }}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              )}

            <div 
              className="top-1/4 right-10 text-red-600 rounded-2xl flex items-center justify-center absolute cursor-pointer " onClick={(e) => { e.stopPropagation();
                                                                                                                                                    setConfirmDeleteJobId(data.job_id)
                                                                                                                                                  }}>
              <TrashIcon className="w-10 h-10 text-red-600" />
            </div>

            <div className="h-full w-2/12 rounded-2xl flex items-center justify-center  ">
              <h1 className="text-black">{data.name}</h1>
            </div>

            <div className="h-full w-2/12 rounded-2xl flex items-center justify-center ">
              <h1 className="text-black text-sm"> {new Date(data.created_at).toLocaleString()}</h1>
            </div>

            <div className="h-full w-2/12 rounded-2xl flex items-center justify-center ">
              <h1 className="text-black text-sm"> {new Date(data.updated_at).toLocaleString()}</h1>
            </div>

            <div className="h-full w-1/12 rounded-2xl flex items-center justify-center">
              <h1 className="text-black">{data.year}</h1>
            </div>

            <div className="h-full w-2/12 rounded-2xl flex items-center justify-center ">
              <h1 className="text-black">{data.company_code}</h1>
            </div>

            <div className="h-full w-1/12 rounded-2xl flex items-center justify-center ">
              <h1 className="text-black">{data.status}</h1>
            </div>

            <div className="h-full w-2/12 rounded-2xl flex items-center justify-center  p-8  ">

            </div>

        </div>
  )
}