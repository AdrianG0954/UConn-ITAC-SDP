/**
 * Blob URLs and PDF bytes for human-verify modals (classification + parsed).
 */

import { PDFDocument } from "pdf-lib";

/** Revoke every `blob:` URL on `payload.data[*].pdfImage`. Safe to call with partial payloads. */
export function revokeBlobUrlsInHumanVerifyPayload(payload) {
  if (!payload?.data) return;
  for (const entry of Object.values(payload.data)) {
    const u = entry?.pdfImage;
    if (typeof u === "string" && u.startsWith("blob:")) {
      URL.revokeObjectURL(u);
    }
  }
}

/**
 * Sequential step: GET /image/:id, blob URL, page count (classification only).
 * Caller owns lifecycle of `row.pdfImage` until revoke.
 */
export async function fetchClassificationPdfRow(api, imageId, mergedEntry) {
  const res = await api.get(`/image/${imageId}`, {}, {}, "arrayBuffer");
  const blobUrl = URL.createObjectURL(
    new Blob([res.data], { type: "application/pdf" }),
  );
  try {
    const pdfDoc = await PDFDocument.load(res.data);
    return {
      row: {
        ...mergedEntry,
        pdfImage: blobUrl,
        pdfName: res.headers.get("x-pdf-name"),
        pageCount: pdfDoc.getPageCount(),
      },
      blobUrl,
    };
  } catch (e) {
    URL.revokeObjectURL(blobUrl);
    throw e;
  }
}

/** Parsed verify: blob URL + name only (no pdf-lib). */
export async function fetchParsedPdfRow(api, imageId, baseEntry) {
  const res = await api.get(`/image/${imageId}`, {}, {}, "arrayBuffer");
  const blobUrl = URL.createObjectURL(
    new Blob([res.data], { type: "application/pdf" }),
  );
  return {
    row: {
      ...baseEntry,
      pdfImage: blobUrl,
      pdfName: res.headers.get("x-pdf-name"),
    },
    blobUrl,
  };
}
