/**
 * Shared helpers for classification/parsed human-verify flows and job resume.
 */

/** True when this bill failed to parse (parse human-verify step). */
export function billHasParseError(bill) {
  return (
    Boolean(bill?.error) ||
    bill?.status === "failed" ||
    Boolean(bill?.error_message)
  );
}

/** Tailwind classes for a small badge showing model confidence (0–1) in classification UI. */
export function classificationConfidenceBadgeClass(confidence) {
  if (typeof confidence !== "number" || !Number.isFinite(confidence)) {
    return "";
  }
  const x = Math.min(1, Math.max(0, confidence));
  if (x < 0.5) {
    return "rounded-md bg-red-100 px-2 py-0.5 font-semibold text-red-800";
  }
  if (x < 0.8) {
    return "rounded-md bg-amber-100 px-2 py-0.5 font-semibold text-amber-900";
  }
  return "rounded-md bg-green-100 px-2 py-0.5 font-semibold text-green-900";
}

function normalizeBillTypeName(name) {
  return typeof name === "string" ? name.toUpperCase() : "ELECTRICITY";
}


/** Normalize GET /bill/{id} JSON into the shape used by verify modals. */
export function billRecordFromApiGet(raw) {
  const typeName =
    typeof raw.bill_type === "string" ? raw.bill_type : raw.bill_type?.name;
  const confidence =
    typeof raw.bill_type_confidence === "number"
      ? raw.bill_type_confidence
      : typeof raw.bill_type?.confidence === "number"
        ? raw.bill_type.confidence
        : null;
  return {
    ...raw,
    bill_type: {
      name: normalizeBillTypeName(typeName),
      confidence,
    },
    pages: [Number(raw.page_start), Number(raw.page_end)],
  };
}

/** Normalized GET /bill row for parse-verify job state (includes `parsed_bill_validation`). */
export function parsedBillRecordFromApiGet(raw) {
  const rest = { ...raw };
  return {
    ...rest,
    page_splits: [Number(raw.page_start), Number(raw.page_end)],
    parsed_bill: raw.parsed_bill || {},
    error: raw.status === "failed" || Boolean(raw.error_message),
  };
}

export function normalizeParsedResponsePayload(payload) {
  if (!payload?.data) return payload;

  const data = Object.fromEntries(
    Object.entries(payload.data).map(([imageId, pdfEntry]) => {
      const bills = Object.fromEntries(
        Object.entries(pdfEntry?.bills || {}).map(([billId, bill]) => {
          const billRest = { ...(bill || {}) };
          return [
            billId,
            {
              ...billRest,
              status:
                bill?.status ||
                (bill?.error || bill?.error_message
                  ? "failed"
                  : "awaiting_confirmation"),
              page_splits: bill?.page_splits || [0, 0],
              parsed_bill: bill?.parsed_bill || {},
              error: Boolean(
                bill?.error || bill?.status === "failed" || bill?.error_message,
              ),
            },
          ];
        }),
      );

      return [
        imageId,
        {
          ...pdfEntry,
          bills,
        },
      ];
    }),
  );

  return {
    ...payload,
    data,
  };
}

/**
 * True when we can ask GET /bill for derived `parsed_bill_validation` (same rules as backend).
 */
function billCanLoadValidationFromApi(bill) {
  if (!bill) return false;
  if (
    bill.error ||
    bill.status === "failed" ||
    Boolean(bill.error_message)
  ) {
    return false;
  }
  if (!bill.parsed_bill || typeof bill.parsed_bill !== "object") return false;
  return true;
}

/**
 * Fetches GET /bill for each bill in the job payload that needs validation and merges
 * `parsed_bill`, `parsed_bill_validation`, and `page_splits` (same as after PATCH Update).
 *
 * POST /jobs/.../parse does not include `parsed_bill_validation`; this applies it as soon
 * as parse returns. Skips bills that already have `parsed_bill_validation` when
 * `skipIfHasValidation` is true (e.g. resume payloads already built from GET /bill).
 */
export async function enrichJobPayloadWithParsedBillValidation(
  api,
  payload,
  options = {},
) {
  const { skipIfHasValidation = true } = options;
  if (!payload?.data) return payload;

  const next = structuredClone(payload);
  const tasks = [];

  for (const [imageId, pdfEntry] of Object.entries(next.data)) {
    for (const [billId, bill] of Object.entries(pdfEntry?.bills || {})) {
      if (!billCanLoadValidationFromApi(bill)) continue;
      if (skipIfHasValidation && bill.parsed_bill_validation != null) continue;

      tasks.push(
        (async () => {
          try {
            const raw = await api.get(`/bill/${billId}`);
            const fresh = parsedBillRecordFromApiGet(raw);
            return { imageId, billId, fresh };
          } catch (e) {
            console.warn(
              `enrichJobPayloadWithParsedBillValidation: GET /bill/${billId} failed`,
              e,
            );
            return null;
          }
        })(),
      );
    }
  }

  if (tasks.length === 0) return next;

  const results = await Promise.all(tasks);
  for (const r of results) {
    if (!r) continue;
    const { imageId, billId, fresh } = r;
    const b = next.data[imageId]?.bills?.[billId];
    if (!b) continue;
    next.data[imageId].bills[billId] = {
      ...b,
      parsed_bill: fresh.parsed_bill,
      parsed_bill_validation: fresh.parsed_bill_validation,
      page_splits: fresh.page_splits,
    };
  }
  return next;
}

/** Deep-merge a parse API response fragment into the existing verify-modal job state. */
export function mergeParseResponseIntoJobState(prev, parsePayload) {
  if (!parsePayload?.data) return prev;
  const updated = structuredClone(prev);
  for (const [imageId, pdfData] of Object.entries(parsePayload.data)) {
    if (!updated.data[imageId]) {
      updated.data[imageId] = pdfData;
      continue;
    }
    updated.data[imageId] = {
      ...updated.data[imageId],
      ...pdfData,
      bills: {
        ...(updated.data[imageId].bills || {}),
        ...(pdfData.bills || {}),
      },
    };
  }
  return updated;
}

/**
 * Preserve the bill ID order returned by GET /jobs/.../bills so the UI doesn't
 * reshuffle newly added bills to the front.
 */
async function fetchBillRecordsInGivenOrder(
  api,
  billIds,
  formatter = billRecordFromApiGet,
) {
  const rows = await Promise.all(
    billIds.map(async (id) => {
      const raw = await api.get(`/bill/${id}`);
      return { id, record: formatter(raw) };
    }),
  );
  return Object.fromEntries(rows.map(({ id, record }) => [id, record]));
}

/**
 * Build `{ data: { [imageId]: { [billsKey]: { ...billId → record } } }, job_id }`
 * for resuming a job (classification uses `info`, parsed uses `bills`).
 *
 * Fetches every bill with one shared `Promise.all` (all GET /bill/:id in parallel).
 * A single batch endpoint would be faster server-side but needs API support.
 */
export async function fetchResumeHumanVerifyPayload(api, jobId, billsKey) {
  const grouped = (await api.get(`/jobs/${jobId}/bills`)).data || {};
  const allIds = [...new Set(Object.values(grouped).flat())];
  const formatter =
    billsKey === "bills" ? parsedBillRecordFromApiGet : billRecordFromApiGet;
  const recordsById =
    allIds.length === 0
      ? {}
      : await fetchBillRecordsInGivenOrder(api, allIds, formatter);
  const data = {};
  for (const [imageId, ids] of Object.entries(grouped)) {
    if (ids.length === 0) {
      if (billsKey === "info") {
        // Resume cannot reconstruct per-PDF classification error text; we only mark the failure.
        data[imageId] = { info: {}, error: true };
      } else {
        data[imageId] = { bills: {} };
      }
    } else {
      data[imageId] = {
        [billsKey]: Object.fromEntries(ids.map((id) => [id, recordsById[id]])),
      };
    }
  }
  return { data, job_id: jobId };
}

/** Default classification `status` when the create-job response omits it. */
function withClassificationStatusDefaults(entry) {
  if (!entry?.info) return { ...entry };
  const info = Object.fromEntries(
    Object.entries(entry.info).map(([billId, bill]) => [
      billId,
      {
        ...bill,
        bill_type: {
          ...bill?.bill_type,
          name: normalizeBillTypeName(bill?.bill_type?.name),
        },
        status: bill?.status ?? "awaiting_confirmation",
      },
    ]),
  );
  return { ...entry, info };
}

/** Shallow clone of job payload `{ data: { [imageId]: entry } }` from props. */
export function cloneJobPayload(data) {
  return { ...data, data: { ...data.data } };
}

/**
 * Clone job payload and apply `withClassificationStatusDefaults` to each image entry.
 * Used when `data` arrives from the server (new job or resume).
 */
export function cloneJobPayloadWithClassificationDefaults(data) {
  const next = cloneJobPayload(data);
  for (const [imageId, entry] of Object.entries(next.data)) {
    next.data[imageId] = withClassificationStatusDefaults({ ...entry });
  }
  return next;
}

export function everyClassificationBillConfirmed(payload) {
  if (!payload?.data) return false;
  return Object.values(payload.data).every((pdf) => {
    if (pdf?.error === true) return false;
    const info = pdf?.info || {};
    const billIds = Object.keys(info);
    if (billIds.length === 0) return false;
    return billIds.every((id) => info[id]?.status === "confirmed");
  });
}

/** True if any PDF still has a classification failure (retry or create-job error). */
export function hasAnyClassificationFailure(payload) {
  if (!payload?.data) return false;
  return Object.values(payload.data).some((pdf) => pdf?.error === true);
}

/**
 * Merge `POST .../classification/retry` JSON into existing classification job payload.
 * Preserves pdfImage / pdfName / pageCount on each image row when present.
 */
export function mergeRetryClassificationIntoJobPayload(prev, retryResponse) {
  const next = { ...prev, data: { ...prev.data } };
  const data = retryResponse?.data || {};
  for (const [imageId, classifyResult] of Object.entries(data)) {
    const prevEntry = next.data[imageId] || {};
    if (classifyResult.error) {
      next.data[imageId] = withClassificationStatusDefaults({
        ...prevEntry,
        error: true,
        error_message: classifyResult.error_message,
        info: {},
      });
    } else {
      const info = {};
      for (const [bid, jobBillInfo] of Object.entries(
        classifyResult.info || {},
      )) {
        info[bid] = {
          pages: jobBillInfo.pages,
          bill_type: {
            name: normalizeBillTypeName(jobBillInfo.bill_type?.name),
            confidence:
              typeof jobBillInfo.bill_type?.confidence === "number"
                ? jobBillInfo.bill_type.confidence
                : null,
          },
          status: "awaiting_confirmation",
        };
      }
      next.data[imageId] = withClassificationStatusDefaults({
        ...prevEntry,
        error: false,
        error_message: undefined,
        info,
      });
    }
  }
  return next;
}
