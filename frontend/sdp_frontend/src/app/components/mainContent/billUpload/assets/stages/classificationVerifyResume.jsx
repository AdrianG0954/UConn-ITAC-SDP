import React, { useEffect, useState } from "react";
import ClassificationHumanVerify from "./classificationHumanVerify";
import { LoadingCircle } from "@/svg_icons";

function transformBill(bill) {
  return {
    ...bill,
    bill_type: { name: bill.bill_type },       // wrap bill_type
    pages: [bill.page_start, bill.page_end]    // add pages array
  };
}

function classificationResume({jobId, api, setPopUpView, selectedJob, responseParsed}) {
    const [data, setData] = useState(null);
    async function buildInfo(idArray) {
    const info = {};

    for (const id of idArray) {
        const url = `/bill/${id}`;
        const response = await api.get(url);
        // You can extract fields from response.data as needed
        info[id] = transformBill(response); 
    }

    return info;
    }

    // Fetch PDF and create blob URL
    async function loadPdf(pdfID) {
        const res = await api.get(`/image/${pdfID}`, {}, {}, "arrayBuffer");
        const blob = new Blob([res.data], { type: "application/pdf" });
        const url = URL.createObjectURL(blob);
        const pdfName = res.headers.get("x-pdf-name");
        return { url, pdfName };
    }

    // Transform the input data into structured format
    async function transformData(inputData) {
        const transformed = {};

        for (const [fileID, infoIDs] of Object.entries(inputData)) {
        transformed[fileID] = {
            info: await buildInfo(infoIDs),
        };
        }

        return transformed;
    }

    // Wrap data with job_id
    async function createFullStructure(input, jobID) {
        const transformedData = await transformData(input.data);
        return {
        data: transformedData,
        job_id: jobID
        };
    }

    const fetchIds = async () => {
        try {
        const url = `/jobs/${jobId.current}/bills`;
        const response = await api.get(url);

        const fullStructure = await createFullStructure(response, jobId.current);
        setData(fullStructure)
        } catch (error) {
        console.error("Failed to fetch jobs:", error);
        }
    };
    
    useEffect(() => {
        fetchIds()
    }, [])

  return (
    <>
        { data !== null ? 
            <ClassificationHumanVerify api={api} setPopUpView={setPopUpView} data={data} responseParsed={responseParsed}  /> 
            :
            <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
              <LoadingCircle className="aspect-square w-32 stroke-background">
              </LoadingCircle>
            </div>
        }
  </>
  );
}

export default classificationResume;

