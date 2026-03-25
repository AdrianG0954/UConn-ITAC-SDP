"use client";
import PDFListItem from "../pdfListItem";
import PDFListItemWithPages from "../pdfListItemWithPages";
import { useEffect, useState } from "react";
import { CloseIcon } from "@/svg_icons";
import HumanEditForm2 from "./humanEditForm1";
import { v4 as uuidv4 } from "uuid";

export default function HumanVerify1({data, setPopUpView, api, responseParsed}) {



  const [json_data, setjson_data] = useState(data);
  const [verificationCheck, setVerificationCheck] = useState({});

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

  function isInfoConfirmed(data) {
    return Object.values(data.data).every((pdf) =>
      Object.values(pdf.info).every((item) => item.status === "confirmed")
    );
  }


  async function loadPdf(pdfID) {
    const res = await api.get(`/image/${pdfID}`, {}, {}, "arrayBuffer");
    const blob = new Blob([res.data], { type: "application/pdf" });
    const url = URL.createObjectURL(blob);

    const pdfName = res.headers.get("x-pdf-name");

    return { url, pdfName };
  }

  useEffect(() => {
    let isMounted = true;
    const urls = [];
    async function fetchAllPdfs() {
      const updatedData = { ...data };
      for (const [key, value] of Object.entries(updatedData.data)) {
        const pdfData = await loadPdf(key);
        value.pdfImage = pdfData.url;
        value.pdfName = pdfData.pdfName;
        urls.push(pdfData.url);
      }
      if (isMounted) setjson_data(updatedData);
    }

    fetchAllPdfs();

    return () => {
      isMounted = false;
      urls.forEach(url => URL.revokeObjectURL(url));
    };
  }, [data, api]);

  function updateBillTypeName(pdfindex, subPDFindex, newName) {
    setjson_data(prev => {
      const updated = { ...prev };

      const pdfNames = Object.keys(updated.data);
      const pdfName = pdfNames[pdfindex];

      const billNames = Object.keys(updated.data[pdfName].info);
      const billName = billNames[subPDFindex];

      updated.data = { ...updated.data };
      updated.data[pdfName] = { ...updated.data[pdfName] };
      updated.data[pdfName].info = { ...updated.data[pdfName].info };

      updated.data[pdfName].info[billName] = {
        ...updated.data[pdfName].info[billName],
        bill_type: {
          ...updated.data[pdfName].info[billName].bill_type,
          name: newName,
        },
      };

      return updated;
    });
  }

  function updateSplit(pdfindex, subPDFindex, newSplit) {
    setjson_data(prev => {
      const updated = { ...prev };

      const pdfNames = Object.keys(updated.data);
      const pdfName = pdfNames[pdfindex];

      const billNames = Object.keys(updated.data[pdfName].info);
      const billName = billNames[subPDFindex];

      updated.data = { ...updated.data };
      updated.data[pdfName] = { ...updated.data[pdfName] };
      updated.data[pdfName].info = { ...updated.data[pdfName].info };

      updated.data[pdfName].info[billName] = {
        ...updated.data[pdfName].info[billName],
        pages: newSplit,
      };

      return updated;
    });
  }

  function markBillClicked(pdfName, billName) {
    setVerificationCheck(prev => {
      const updated = { ...prev };

      if (!updated[pdfName]) {
        updated[pdfName] = new Set();
      }

      updated[pdfName].add(billName);

      return updated;
    });
  }

  function isPDFComplete(pdfName) {
    const totalBills = Object.keys(data.data[pdfName]?.info || {}).length;

    const clickedBills = verificationCheck[pdfName]?.size || 0;

    return clickedBills === totalBills && totalBills > 0;
  }

  function areAllPDFsComplete() {
  if (!data?.data) return false;

  return Object.keys(data.data).every((pdfName) => isPDFComplete(pdfName));
  }

  function convertInfoToBillList(apiResponse) {
    const result = [];

    if (!apiResponse?.data) return result;

    // Loop through each file entry in data
    Object.values(apiResponse.data).forEach(fileEntry => {
      if (!fileEntry?.info) return;

      // Loop through each bill inside info
      Object.entries(fileEntry.info).forEach(([billId, billData]) => {
        result.push({
          bill_id: billId,
          pages: billData.pages || [],
          bill_type: billData.bill_type?.name?.toLowerCase() || null
        });
      });
    });

    return result;
  }

  async function confirmJob(jobId) {
    try {
      // Convert the current JSON state into a bill list
      const billsToConfirm = convertInfoToBillList(json_data);

      if (billsToConfirm.length === 0) {
        console.warn("No bills to confirm");
        return;
      }


      const url = `/jobs/${jobId}/bills/confirm-classification`;
      
      // Send PATCH request with body
      const response = await api.patch(url, billsToConfirm, {
        headers: {
          // Content-Type is already set by ApiClient, but you can override if needed
          "Content-Type": "application/json",
        },
      });

      alert("Bills confirmed successfully!");
      setPopUpView("")
    } catch (error) {
      console.error("Failed to confirm bills:", error);
      alert("Failed to confirm bills, check console for details.");
    }
  }

  const [pdfindex, setPDFindex] = useState(0);
  const [subPDFindex, setSubPDFindex] = useState(null);

  const pdfList = Object.values(data.data || {});
  const currentPDF = pdfList[pdfindex] || {};
  const billEntries = Object.entries(currentPDF.info || {});
  useEffect(() => {setSubPDFindex(null)}, [pdfindex])
  const currentBill = billEntries[subPDFindex] || null;

  return (
          <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">

            <div className="h-full w-3/4 flex items-center justify-center flex-row relative space-x-4">

                <div className="flex flex-row w-full h-full pt-4 pb-4">

                  <iframe
                      src={`${currentPDF.pdfImage}#page=${
                        (currentBill?.[1]?.pages?.[0] ?? 0) + 1
                      }`}
                    className="h-full bg-blue-400 w-full"
                  />

                </div>

                    <div className="flex flex-col min-w-md ">

                        <div className="h-36 w-full bg-foreground border-4 rounded-lg border-darker_foregrund p-2 mb-2 flex flex-col ">
                            <h1 className="text-text_color text-start text-2xl mb-2 font-bold">PDFs</h1>
                            <div className="flex flex-row w-full space-x-8 overflow-x-scroll h-full">

                                {Object.keys(data.data).map((item, index) => {

                                  const complete = isPDFComplete(item);

                                  return (
                                    <div key={index}>
                                      <PDFListItem
                                        item={{ name: data.data[item].pdfName }}
                                        index={index}
                                        pdfindex={pdfindex}
                                        setPDFindex={setPDFindex}
                                        isComplete={complete}
                                      />
                                    </div>
                                  );
                                })}

                            </div>
                        </div>

                        <div className="h-30 w-full bg-foreground border-4 rounded-lg border-darker_foregrund p-2 mb-2 flex flex-col">
                            <h1 className="text-text_color text-start text-lg mb-2 font-bold">Bills</h1>
                            <div className="flex flex-row w-full space-x-8 overflow-x-scroll h-full">

                              {Object.entries(
                                Object.values(data.data)[pdfindex]?.info || {}
                              ).map(([billName, billData], index) => {

                                const pdfName = Object.keys(data.data)[pdfindex];

                                return (
                                  <div key={index}>
                                    <PDFListItemWithPages
                                      item={{
                                        name: billName,
                                        data: billData,
                                        PDFName: pdfName
                                      }}
                                      index={index}
                                      subPDFindex={subPDFindex}
                                      verificationCheck={verificationCheck}
                                      setSubPDFindex={(i) => {
                                        setSubPDFindex(i);
                                        markBillClicked(pdfName, billName);
                                      }}
                                    />
                                  </div>
                                );
                              })}
                        </div>
                        </div>


                        <div className="h-[600px] w-full bg-foreground border-4 rounded-lg border-darker_foregrund p-2 text-black overflow-y-scroll">
                          <div className="border-b-2 border-darker_foregrund flex flex-row justify-between">
                              <h1 className="text-text_color text-start text-2xl mb-2 font-semibold">Human Verification</h1>
                              
                              
                              <div
                                className={`w-32 h-8 bg-darker_foregrund font-bold rounded-2xl
                                  ${areAllPDFsComplete() ? "opacity-100 cursor-pointer " : "opacity-50 cursor-not-allowed"}`}
                                onClick={() => {
                                  if (areAllPDFsComplete()) {
                                    confirmJob(json_data.job_id);
                                  }
                                }}
                              >
                                Confirm
                              </div>



                          </div>

                          {currentBill && (
                            <HumanEditForm2
                              subPDFindex={subPDFindex}
                              pdfindex={pdfindex} 
                              updateBillTypeName={updateBillTypeName}
                              updateSplit={updateSplit}
                              name={currentBill[0]}
                              data={currentBill[1]}
                            />
                          )}

                        </div>

                    </div>

                  <button onClick={() => {setPopUpView("")}}>
                      <CloseIcon color="#FFFFFF" className="fill-white absolute h-12 w-12 top-10 left-6/6"></CloseIcon>
                  </button>

                  <button
                    onClick={() => {
                      if (isInfoConfirmed(json_data)) {
                        parseJob(json_data.job_id);
                      }
                    }}
                    disabled={!isInfoConfirmed(json_data)}
                    className={`bg-background text-black absolute h-12 w-32 top-64 left-6/6 font-bold rounded-2xl
                      ${isInfoConfirmed(json_data) ? "opacity-100 cursor-pointer" : "opacity-50 cursor-not-allowed"}`}
                  >
                    Parse
                  </button>


            </div>

          </div> 
  )
}