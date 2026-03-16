"use client";
import PDFListItem from "../pdfListItem";
import { useState } from "react";
import { CloseIcon } from "@/svg_icons";
import HumanVerify1 from "./humanVerify1";
import { LoadingCircle } from "@/svg_icons";

export default function UploadFilesStageOne({uploadedPDFFiles, setPopUpView, createJobFromUploadedFiles, api, responseParsed}) {
  const [pdfindex, setPDFindex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [inputYear, setInputYear] = useState(""); // initial value empty
  const [cCode, setCCode] = useState(""); // initial value empty
  const [jobName, setJobName] = useState(""); // initial value empty
  const isFormValid = jobName && inputYear && cCode;
  async function proccesing() {
    setLoading(true)
    const data = await createJobFromUploadedFiles(cCode, inputYear, uploadedPDFFiles, jobName)
    setData(data)
  }

  return (

    <>
      
      { data !== null ? 
        
        <HumanVerify1 data={data} setPopUpView={setPopUpView} api={api} responseParsed={responseParsed}></HumanVerify1>

      : data === null && loading === true ?

        <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
          <div className="h-11/12 w-3/4 flex items-center justify-center flex-row space-x-12 relative">

          <LoadingCircle className="aspect-square w-32 stroke-background">
          </LoadingCircle>

          </div>




        </div>

        :

          <div className="bg-black/50 h-full w-full absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center">
            <div className="h-11/12 w-3/4 flex items-center justify-center flex-row space-x-12 relative">
                  <div className="h-full w-1/6 bg-foreground border-4 rounded-lg border-darker_foregrund p-2 ">
                    <h1 className="text-text_color text-start text-2xl mb-2">Preview</h1>
                      {uploadedPDFFiles.map((item, index) => (
                        <PDFListItem key={index} item={item} index={index} pdfindex={pdfindex} setPDFindex={setPDFindex}></PDFListItem>
                      ))}
                  </div>

                  <iframe
                    src={URL.createObjectURL(uploadedPDFFiles[pdfindex])}
                    title={uploadedPDFFiles[pdfindex].name}
                    className="h-full w-4/6 bg-blue-400"
                  />
                  
                  <div className="h-full w-1/6 space-y-8">

                    <div className="h-fit w-full bg-foreground border-4 rounded-lg border-darker_foregrund p-2 space-y-8">



                        <div className="w-full h-20 text-center text-text_color">
                          <h1 className="w-full h-1/2 text-start text-xl text-text_color">Name:</h1>

                          <input
                            className="w-full h-1/2 border border-text_color rounded-lg p-2 bg-background"
                            value={jobName}
                            onChange={(e) => setJobName(e.target.value)}
                          />

                        </div>


                        <div className="w-full h-20 text-center text-text_color">
                          <h1 className="w-full h-1/2 text-start text-xl">Year:</h1>

                          <input
                            className="w-full h-1/2 border border-text_color rounded-lg p-2 bg-background"
                            value={inputYear}
                            onChange={(e) => setInputYear(e.target.value)}
                          />

                        </div>

                        <div className="w-full h-20 text-center text-text_color">
                          <h1 className="w-full h-1/2 text-start text-xl text-text_color">Company ID:</h1>

                          <input
                            className="w-full h-1/2 border border-text_color rounded-lg p-2 bg-background"
                            value={cCode}
                            onChange={(e) => setCCode(e.target.value)}
                          />

                        </div>




                    </div>

                    <div
                      className={`flex items-center justify-center h-12 w-full border-4 rounded-lg border-darker_foregrund
                        ${isFormValid ? "bg-foreground cursor-pointer opacity-100" : "bg-foreground opacity-50 cursor-not-allowed"}`}
                      onClick={() => {
                        if (isFormValid) {
                          proccesing();
                        }
                      }}
                    >
                      <h1 className="text-2xl text-text_color font-semibold">Create Job</h1>
                    </div>

                  </div>

                  <button onClick={() => {setPopUpView("")}}>
                      <CloseIcon color="#FFFFFF" className="fill-white absolute h-12 w-12 top-0/3 left-6/6 cursor-pointer"></CloseIcon>
                  </button>
            </div>
          </div> 
      }
    </>
  )
}