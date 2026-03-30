"use client";
import { useState, useEffect } from "react";
const billTypes = [
  "ELECTRICITY",
  "WATER",
  "GAS",
];

export default function classificationEditForm({name, data, index, setSubPDFindex, subPDFindex, pdfindex, updateBillTypeName, updateSplit}) {

  const [initType, setInitType] = useState(data.bill_type.name);

  const [startPage, setStartPage] = useState(data.pages[0] + 1);
  const [endPage, setEndPage] = useState(data.pages[1] + 1);

  // sync when data changes externally
  useEffect(() => {
    setStartPage(data.pages[0] + 1);
    setEndPage(data.pages[1] + 1);
  }, [data.pages]);

  useEffect(() => {
    updateSplit(pdfindex, subPDFindex, [
      startPage - 1,
      endPage - 1
    ]);
  }, [startPage, endPage]);



  return (
    <div className=" w-full h-full flex flex-col">


        <div className="w-full flex flex-col">
      
          <div className="text-start text-2xl font-semibold">
              <h1>Perdicted Bill Type:</h1>
          </div>

          <div>

            <select
              value={initType}
              className={`text-start border-b-2 px-2 py-1 rounded text-black ${
                data.bill_type.confidence === 1
                  ? "border-green-500"
                  : data.bill_type.confidence === 0
                  ? "border-red-500"
                  : "border-gray-400"
              }`}
              onChange={(e) => {
                updateBillTypeName(pdfindex, subPDFindex, e.target.value);
                setInitType(e.target.value)
              }}
            >
              {billTypes.map(type => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>

          </div>

        </div>

        <div className="">
          <div className="text-start text-2xl font-semibold">
              <h1>Perdicted Bill Splits:</h1>
          </div>

          <div>

          <div 
            className={`text-start border-b-2 flex flex-row space-x-8 ${
              data.bill_type.confidence === 1
                ? "border-green-500"
                : data.bill_type.confidence === 0
                ? "border-red-500"
                : "border-gray-400"
            }`}
          >

          {/* Bill split editor */}
          <div className="text-start flex flex-row space-x-8">

            <div className="flex flex-row items-center space-x-2">
              <label>Start Page:</label>
              <input
                type="number"
                value={startPage}
                min={1}
                className="w-16 border rounded px-1 text-black"

                onChange={(e) => setStartPage(Number(e.target.value))}
                
              />
            </div>

            <div className="flex flex-row items-center space-x-2">
              <label>End Page:</label>
              <input
                type="number"
                value={endPage}
                min={1}
                className="w-16 border rounded px-1 text-black"
                onChange={(e) => setEndPage(Number(e.target.value))}
              />
            </div>

          </div>
          </div>

          </div>
        </div>
    </div>

  )
}