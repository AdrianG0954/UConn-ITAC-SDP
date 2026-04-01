/**
 * Safe PDF iframe URL for human-verify modals (classification + parsing).
 * Returns null until the blob URL exists — avoids `GET /undefined`.
 */
export function buildPdfIframeSrc(pdfObjectUrl, startPageZeroBased) {
  if (pdfObjectUrl == null || pdfObjectUrl === "") return null;
  const page = Math.max(0, Number(startPageZeroBased) || 0) + 1;
  return `${pdfObjectUrl}#page=${page}`;
}
