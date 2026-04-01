"use client";

export default function ParsedEditForm({
  json_data,
  pdfindex,
  subPDFindex,
  updateField,
}) {
  if (pdfindex === null || subPDFindex === null) {
    return <p className="text-text_color/60">No bill selected</p>;
  }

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

      // Charge-style maps (numeric line items)
      if (
        typeof value === "object" &&
        !Array.isArray(value) &&
        Object.keys(value).some(
          (k) => k.includes("kWh") || k.includes("KW") || k.includes("$"),
        )
      ) {
        return (
          <section
            key={currentPath.join(".")}
            className="mb-4 min-w-0 rounded-lg border border-darker_foregrund/50 bg-foreground/40 p-3 sm:p-4"
          >
            <h2 className="mb-3 break-words text-base font-semibold capitalize text-text_color">
              {key.replaceAll("_", " ")}
            </h2>
            <ul className="min-w-0 space-y-3">
              {Object.entries(value).map(([desc, amount]) => (
                <li key={desc} className="min-w-0">
                  <label className="mb-1 block min-w-0 break-words text-sm text-text_color/80">
                    {desc}
                  </label>
                  <input
                    type="number"
                    className="box-border w-full min-w-0 max-w-full rounded border border-zinc-400 bg-white px-3 py-2 text-base sm:max-w-xs"
                    value={amount ?? ""}
                    onChange={(e) =>
                      handleChange(
                        [...currentPath, desc],
                        Number(e.target.value),
                      )
                    }
                  />
                </li>
              ))}
            </ul>
          </section>
        );
      }

      if (typeof value === "object" && !Array.isArray(value)) {
        const Heading = level === 1 ? "h2" : "h3";
        return (
          <div
            key={currentPath.join(".")}
            className="mb-4 min-w-0 border-l-2 border-darker_foregrund/60 pl-3 sm:pl-4"
          >
            <Heading className="mb-3 break-words text-lg font-bold capitalize text-text_color sm:text-xl">
              {key.replaceAll("_", " ")}
            </Heading>
            <div className="min-w-0 space-y-0">
              {renderObject(value, currentPath, level + 1)}
            </div>
          </div>
        );
      }

      const isNumber = typeof value === "number";
      return (
        <div
          key={currentPath.join(".")}
          className="min-w-0 border-b border-darker_foregrund/25 py-2.5 last:border-b-0"
        >
          <label className="mb-1.5 block min-w-0 break-words text-sm font-medium capitalize text-text_color/90">
            {key.replaceAll("_", " ")}
          </label>
          <input
            type={isNumber ? "number" : "text"}
            className="box-border w-full min-w-0 max-w-full rounded border border-zinc-400 bg-white px-3 py-2 text-base"
            value={value ?? ""}
            onChange={(e) =>
              handleChange(
                currentPath,
                isNumber ? Number(e.target.value) : e.target.value,
              )
            }
          />
        </div>
      );
    });
  };

  return (
    <div className="min-w-0 w-full max-w-full text-base">
      {bill?.parsed_bill ? (
        <div className="min-w-0 space-y-1">
          {renderObject(bill.parsed_bill)}
        </div>
      ) : (
        <p className="text-text_color/70">No bill data available</p>
      )}
    </div>
  );
}
