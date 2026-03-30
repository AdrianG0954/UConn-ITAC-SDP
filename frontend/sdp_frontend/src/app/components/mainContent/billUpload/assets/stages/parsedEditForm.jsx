"use client";

export default function parsedEditForm({ json_data, pdfindex, subPDFindex, updateField }) {
  if (pdfindex === null || subPDFindex === null) return <p>No bill selected</p>;

  const pdfID = Object.keys(json_data.data)[pdfindex];
  const billID = Object.keys(json_data.data[pdfID].bills)[subPDFindex];
  const bill = json_data.data[pdfID].bills[billID];

  const handleChange = (path, value) => {
    updateField(pdfindex, subPDFindex, path, value);
  };

  const renderObject = (obj, path = [], level = 1) => {
    return Object.entries(obj).map(([key, value]) => {
      const currentPath = [...path, key];

      if (value === null) return null;

      // 🔹 Charge maps
      if (typeof value === "object" && !Array.isArray(value) &&
          Object.keys(value).some(k => k.includes("kWh") || k.includes("KW") || k.includes("$"))) {
        return (
          <div key={currentPath.join(".")} className="mb-4 ml-4">
            <h2 className="font-semibold capitalize mb-2">{key.replaceAll("_", " ")}</h2>
            {Object.entries(value).map(([desc, amount]) => (
              <div key={desc} className="flex gap-3 mb-2 items-center">
                <label className="w-[420px] text-sm">{desc}</label>
                <input
                  type="number"
                  className="border px-2 py-1 rounded w-32"
                  value={amount ?? ""}
                  onChange={e =>
                    handleChange([...currentPath, desc], Number(e.target.value))
                  }
                />
              </div>
            ))}
          </div>
        );
      }

      // 🔹 Nested object
      if (typeof value === "object" && !Array.isArray(value)) {
        const Heading = level === 1 ? "h1" : "h2";
        return (
          <div key={currentPath.join(".")} className="mb-6">
            <Heading className="font-bold capitalize mb-2">{key.replaceAll("_", " ")}</Heading>
            <div className="ml-4">{renderObject(value, currentPath, level + 1)}</div>
          </div>
        );
      }

      // 🔹 Primitive field
      const isNumber = typeof value === "number";
      return (
        <div key={currentPath.join(".")} className="flex items-center gap-3 mb-2">
          <label className="w-64 capitalize text-sm">{key.replaceAll("_", " ")}</label>
          <input
            type={isNumber ? "number" : "text"}
            className="border px-2 py-1 rounded w-40"
            value={value ?? ""}
            onChange={e => handleChange(currentPath, isNumber ? Number(e.target.value) : e.target.value)}
          />
        </div>
      );
    });
  };

  return (
    <div className="p-6 max-w-4xl">
      {bill?.parsed_bill ? renderObject(bill.parsed_bill) : <p>No bill data available</p>}
    </div>
  );
}