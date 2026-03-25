"use client";
import { useEffect, useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { TrashIcon } from "@heroicons/react/24/solid";

export default function JobCard({stage, setPopUpView, data, api, responseParsed, selectedJob, setShowConfirm, showConfirm}) {

  async function parseJob(jobId) {
    try {
      setPopUpView("loading");   // show loading BEFORE request

        let url = `/jobs/${jobId}/bills`;
        
        const response = await api.get(url);

        const result = Object.entries(response.data).map(([image_id, bill_ids]) => ({
          image_id,
          bill_ids
        }));


        url = `/jobs/${jobId}/parse`;

        const responseParsedData = await api.post(
          url, 
          result,
                {
        "Idempotency-Key": uuidv4()
      }
        
        );

      responseParsed.current = responseParsedData
      setPopUpView("humanVerify2"); // show after request completes

    } catch (error) {
      console.error("Failed to parse job:", error);
      alert("Failed to parse job, check console for details.");
      setPopUpView(null); // optional: reset UI if request fails
    }
  }

  async function deleteJob(jobId) {
    try {
        setPopUpView("loading");   // show loading BEFORE request

        let url = `/jobs/${jobId}`;
        
        const response = await api.delete(url);

        setPopUpView(""); // show after request completes

    } catch (error) {
      console.error("Failed to delete job:", error);
      alert("Failed to delete job, check console for details.");
      setPopUpView(null); // optional: reset UI if request fails
    }
  }

  
  return (

        <div className="border-2 border-darker_foregrund w-full h-24 rounded-lg flex items-center relative" >

              {showConfirm && (
                <div className="fixed inset-0 flex items-center justify-center bg-black/20 bg-opacity-50 z-50 text-black">
                  <div className="bg-white p-6 rounded-xl shadow-lg w-80 text-center">
                    <p className="mb-6 text-sm">Are you sure you want to delete this job?</p>
                    <h2 className="text-lg font-bold mb-4">Job Name: {data.name}</h2>

                    <div className="flex justify-between">
                      <button
                        className="px-4 py-2 bg-gray-300 rounded cursor-pointer"
                        onClick={() => setShowConfirm(false)}
                      >
                        Cancel
                      </button>

                      <button
                        className="px-4 py-2 bg-red-600 text-white rounded cursor-pointer"
                        onClick={() => {
                          deleteJob(data.job_id); // your API call
                          setShowConfirm(false);
                        }}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              )}

            <div 
              className="top-3/4 right-2 text-red-600 rounded-2xl flex items-center justify-center absolute cursor-pointer"
              onClick={() => setShowConfirm(true)}>
              <TrashIcon className="w-4 h-4 text-red-600" />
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


              {data.status == "classified" ?
                <button className="w-full h-12 bg-black rounded-2xl cursor-pointer font-bold" onClick={() => {
                                                                                                                setPopUpView("humanVerify1Resume")
                                                                                                                selectedJob.current = data.job_id}}>
                  Continue
                </button>
              :
                null
              }

              {data.status == "parsed" ?
                <button className="w-full h-12 bg-black rounded-2xl cursor-pointer font-bold" onClick={() => {
                                                                                                                setPopUpView("humanVerify2Resume")
                                                                                                                selectedJob.current = data.job_id}}>
                  Continue
                </button>
              :
                null
              }



            </div>

        </div>
  )
}