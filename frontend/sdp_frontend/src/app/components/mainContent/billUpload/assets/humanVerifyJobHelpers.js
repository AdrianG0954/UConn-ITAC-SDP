/**
 * Shared helpers for classification/parsed human-verify flows and job resume.
 */

/** Normalize GET /bill/{id} JSON into the shape used by verify modals. */
export function billRecordFromApiGet(raw) {
  return {
    ...raw,
    bill_type: { name: raw.bill_type },
    pages: [raw.page_start, raw.page_end],
  };
}

function compareBillRowsByPageRange(a, b) {
  const sa = a.record.pages?.[0] ?? 0;
  const sb = b.record.pages?.[0] ?? 0;
  if (sa !== sb) return sa - sb;
  const ea = a.record.pages?.[1] ?? 0;
  const eb = b.record.pages?.[1] ?? 0;
  if (ea !== eb) return ea - eb;
  return String(a.id).localeCompare(String(b.id));
}

/**
 * GET /jobs/.../bills returns bill IDs in DB order; sort by page range so
 * "Bill 0" matches document order (same idea as fresh classification).
 */
export async function fetchBillRecordsSortedByPageRange(api, billIds) {
  const rows = await Promise.all(
    billIds.map(async (id) => {
      const raw = await api.get(`/bill/${id}`);
      return { id, record: billRecordFromApiGet(raw) };
    }),
  );
  rows.sort(compareBillRowsByPageRange);
  return Object.fromEntries(rows.map(({ id, record }) => [id, record]));
}

/**
 * Build `{ data: { [imageId]: { [billsKey]: { ...billId → record } } }, job_id }`
 * for resuming a job (classification uses `info`, parsed uses `bills`).
 */
export async function fetchResumeHumanVerifyPayload(api, jobId, billsKey) {
  const grouped = (await api.get(`/jobs/${jobId}/bills`)).data || {};
  const data = {};
  for (const [imageId, ids] of Object.entries(grouped)) {
    data[imageId] = {
      [billsKey]: await fetchBillRecordsSortedByPageRange(api, ids),
    };
  }
  return { data, job_id: jobId };
}

/** Default classification `status` when the create-job response omits it. */
export function withClassificationStatusDefaults(entry) {
  if (!entry?.info) return { ...entry };
  const info = Object.fromEntries(
    Object.entries(entry.info).map(([billId, bill]) => [
      billId,
      { ...bill, status: bill?.status ?? "awaiting_confirmation" },
    ]),
  );
  return { ...entry, info };
}

export function everyClassificationBillConfirmed(payload) {
  if (!payload?.data) return false;
  return Object.values(payload.data).every(
    (pdf) =>
      pdf?.info &&
      Object.values(pdf.info).every((b) => b?.status === "confirmed"),
  );
}

/** Body for PATCH .../confirm-parse from parsed human-verify `jsonData`. */
export function parseConfirmRequestBody(jsonData) {
  const rows = [];
  if (!jsonData?.data) return rows;
  for (const fileEntry of Object.values(jsonData.data)) {
    if (!fileEntry?.bills) continue;
    for (const [billId, billData] of Object.entries(fileEntry.bills)) {
      rows.push({
        bill_id: billId,
        parsed_bill: billData.parsed_bill || {},
      });
    }
  }
  return rows;
}
