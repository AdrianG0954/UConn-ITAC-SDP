/**
 * Pure helpers and layout constants for parsed bill edit UI.
 * Used by ParsedEditForm.jsx and ParsedEditFormParts.jsx.
 */
export const PARSED_FIELD_ROW_OUTER =
  "min-w-0 border-b border-darker_foregrund/25 py-2.5 last:border-b-0";

export const PARSED_MODAL_OVERLAY =
  "fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4";

export const PARSED_MODAL_PANEL =
  "w-full max-w-lg rounded-xl bg-white p-6 text-black shadow-lg";

export function sectionNeedsAttention(section) {
  if (!section || typeof section !== "object") return false;
  const status = section.status;
  return status === "missing" || status === "warn" || status === "fail";
}

/** Lowercase; if API sends `unknown`, fall back to classified bill type name (e.g. GAS → gas). */
export function coalesceParsedBillKind(validationKind, billTypeName) {
  let k = String(validationKind ?? "").toLowerCase();
  if (k && k !== "unknown") return k;
  const fb = String(billTypeName ?? "").toLowerCase();
  if (["electricity", "gas", "fuel", "water"].includes(fb)) return fb;
  return k || "unknown";
}

/**
 * Electricity, gas, fuel, and water use a single `total` validation section. When it fails,
 * show the long mismatch copy on one anchor row only (see `singleTotalValidationMismatchAnchorKey`).
 */
export function gasWaterFuelWaterSingleTotalMismatchActive(validation, billTypeName) {
  if (!validation?.sections) return false;
  const k = coalesceParsedBillKind(validation?.kind, billTypeName);
  if (k !== "electricity" && k !== "gas" && k !== "fuel" && k !== "water") return false;
  return sectionWantsMismatchExplanation(validation.sections.total);
}

export function showFieldLevelMismatchExplainer(
  mismatchEntry,
  consolidateSingleTotalSection,
  pathSegments,
  singleTotalMessageAnchorKey,
) {
  if (!mismatchEntry) return false;
  if (!consolidateSingleTotalSection) return true;
  if (mismatchEntry.sectionKey !== "total") return true;
  // Total validation issues are shown only in the top banner, not under individual fields.
  return false;
}

/** Coerce API `confidence` to a finite number in [0, 1], or null. */
export function asSectionConfidence(raw) {
  if (raw == null || raw === "") return null;
  const n = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(n)) return null;
  return Math.min(1, Math.max(0, n));
}

/** True when the UI would show 100% (must match row tinting vs `confidencePercentLabel`). */
export function confidenceUiShows100Percent(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return false;
  return Math.round(x * 100) >= 100;
}

/**
 * When to attach mismatch copy / field wiring — same cases as red row tint
 * (`mismatchHighlightForSectionConfidence`). Status can be `ok` for small
 * deltas while confidence still rounds below 100% in the UI.
 */
export function sectionWantsMismatchExplanation(section) {
  if (!section || typeof section !== "object") return false;
  if (sectionNeedsAttention(section)) return true;
  if (section.status === "ok" && section.confidence != null) {
    return !confidenceUiShows100Percent(section.confidence);
  }
  return false;
}

export function parsedValidationBadgeClass(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return "";
  if (x < 0.5) return "rounded-md bg-red-100 px-2 py-0.5 font-semibold text-red-800";
  if (x < 0.8) return "rounded-md bg-amber-100 px-2 py-0.5 font-semibold text-amber-900";
  return "rounded-md bg-green-100 px-2 py-0.5 font-semibold text-green-900";
}

export function confidencePercentLabel(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return "";
  return `${Math.round(x * 100)}%`;
}

export function buildMismatchFieldConfig(validation, billTypeName) {
  const sections = validation?.sections || {};
  const kind = coalesceParsedBillKind(validation?.kind, billTypeName);
  const config = {};

  const addSection = (sectionKey, paths) => {
    const section = sections?.[sectionKey];
    if (!section || !sectionWantsMismatchExplanation(section)) return;
    config[sectionKey] = { sectionKey, section, paths };
  };

  if (kind === "electricity") {
    addSection("total", [
      "total_current_charges",
      "supply_charges",
      "delivery_charges",
      "other_charges",
      "sales_tax",
      "late_fees",
      "fixed_fees",
    ]);
    return config;
  }

  // Non-electricity: gas/water/fuel may use grouped rows (supply/delivery/other) when present.
  addSection("supply", ["supply_charges"]);
  addSection("delivery", ["delivery_charges"]);
  addSection("other", ["other_charges", "sales_tax", "late_fees"]);

  let totalPaths = ["total_current_charges"];
  if (kind === "gas" || kind === "fuel") {
    totalPaths = [
      "total_current_charges",
      "total_usage_charges",
      "other_charges",
      "sales_tax",
      "late_fees",
    ];
  } else if (kind === "water") {
    totalPaths = [
      "total_current_charges",
      "costs",
      "other_charges",
      "sales_tax",
      "late_fees",
    ];
  }
  addSection("total", totalPaths);

  return config;
}

export function formatMismatchAmount(n) {
  if (typeof n !== "number" || !Number.isFinite(n)) return "—";
  return `$${n.toFixed(2)}`;
}

export function mismatchMessageForSection(sectionKey, section, validationKind) {
  if (!section) return "";
  const sumLabel = formatMismatchAmount(section.actual);
  const subtotalLabel = formatMismatchAmount(section.expected);
  const vk = String(validationKind ?? "").toLowerCase();
  if (sectionKey === "total") {
    if (vk === "electricity") {
      return `Sum of supply charges, delivery charges, other charges, sales tax, late fees, and fixed fees (${sumLabel}) does not match total current charges (${subtotalLabel}).`;
    }
    if (vk === "gas" || vk === "fuel") {
      return `Sum of usage charges, other charges, sales tax, and late fees (${sumLabel}) does not match total current charges (${subtotalLabel}).`;
    }
    if (vk === "water") {
      return `Sum of water costs, other charges, sales tax, and late fees (${sumLabel}) does not match total current charges (${subtotalLabel}).`;
    }
    return `Calculated total (${sumLabel}) does not match total current charges (${subtotalLabel}).`;
  }
  if (sectionKey === "supply") {
    return `Total of supply items (${sumLabel}) does not match the supply subtotal (${subtotalLabel}).`;
  }
  if (sectionKey === "delivery") {
    return `Total of delivery items (${sumLabel}) does not match the delivery subtotal (${subtotalLabel}).`;
  }
  if (sectionKey === "other") {
    return `Total of other charges (${sumLabel}) does not match the other subtotal (${subtotalLabel}).`;
  }
  return `Total (${sumLabel}) does not match subtotal (${subtotalLabel}).`;
}

/**
 * Full message for total validation when it should be shown at the top of the form.
 */
export function parsedBillTopValidationAlert(validation, billTypeName) {
  const total = validation?.sections?.total;
  if (!total || typeof total !== "object") return null;
  if (!sectionWantsMismatchExplanation(total)) return null;
  const kind = coalesceParsedBillKind(validation?.kind, billTypeName);
  return mismatchMessageForSection("total", total, kind);
}

/** Key / Type / Value row in the add-field modal: same visual height for input vs native select. */
export const ADD_MODAL_CONTROL =
  "box-border h-10 min-h-[2.5rem] w-full rounded border border-zinc-300 bg-white px-3 text-base leading-normal text-black";

export const PARSED_TEXT_INPUT =
  "box-border w-full min-w-0 max-w-full rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black";

/** Parsed confidence Info header row — not tinted with mismatch red/green. */
export const PARSED_CONFIDENCE_SUMMARY_STRIP =
  "mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-darker_foregrund/25 bg-foreground/10 px-4 py-3.5 text-sm text-text_color/90 sm:px-5 sm:py-4";

export const PARSED_MISMATCH_HIGHLIGHT_RED = {
  row:
    "min-w-0 border-b border-darker_foregrund/25 py-3.5 last:border-b-0 rounded-lg border border-red-300 bg-red-50/40 px-3 sm:px-4",
  input: `${PARSED_TEXT_INPUT} border-red-500 bg-red-50/60 px-3.5 py-3 sm:px-4`,
  inlineMessage: "mb-2 mt-0.5 text-xs leading-relaxed text-red-900",
  sectionShell:
    "border-red-500 bg-red-50/30 p-1 shadow-sm shadow-red-900/15 sm:p-1.5",
  sectionBanner:
    "mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-xs leading-relaxed text-red-950 sm:px-4 sm:py-3",
};

export const PARSED_MISMATCH_HIGHLIGHT_NEUTRAL = {
  row: PARSED_FIELD_ROW_OUTER,
  input: PARSED_TEXT_INPUT,
  inlineMessage: "mb-2 mt-0.5 text-xs leading-relaxed text-text_color/80",
  sectionShell: "bg-foreground/25 p-1 sm:p-1.5",
  sectionBanner:
    "mb-3 rounded-lg border border-darker_foregrund/30 bg-foreground/10 px-3 py-2.5 text-xs leading-relaxed text-text_color/90 sm:px-4 sm:py-3",
};

/** Flat maps whose keys look like utility line descriptors (not generic nested objects). */
export function isChargeStyleLineItemMap(value, fieldKey) {
  if (typeof value !== "object" || value == null || Array.isArray(value)) {
    return false;
  }
  const keys = Object.keys(value);
  // Empty maps still use the line-item editor so users can add the first row.
  if (fieldKey === "other_charges" && keys.length === 0) {
    return true;
  }
  if (fieldKey === "costs" && keys.length === 0) {
    return true;
  }
  // Heuristic: flat "description -> amount" maps often include units/currency in the *description*.
  // Avoid treating the top-level unit buckets themselves ("kwh"/"kw"/"kva") as line items.
  if (
    keys.some((k) => {
      const s = String(k);
      const sl = s.toLowerCase();
      if (sl === "kwh" || sl === "kw" || sl === "kva") return false;
      return sl.includes("kwh") || sl.includes("kw") || s.includes("$");
    })
  ) {
    return true;
  }
  // Gas/water: other_charges is a flat label → amount map (same row pattern as electric line items).
  if (
    fieldKey === "other_charges" &&
    keys.length > 0 &&
    keys.every((k) => typeof value[k] === "number")
  ) {
    return true;
  }
  // Water: costs.supply / costs.sewer (numeric fields only).
  if (
    fieldKey === "costs" &&
    keys.length > 0 &&
    keys.every((k) => typeof value[k] === "number")
  ) {
    return true;
  }
  return false;
}

/**
 * Collapsible object sections: folded by default when empty or when validation is fine, so
 * subfields (and Add field) stay hidden until the user expands. Opens automatically only when
 * this section should show a mismatch / confidence explanation.
 *
 * `mismatchFieldEntry` comes from getMismatchFieldEntryForPath; use entry.section with
 * sectionWantsMismatchExplanation (not mere presence of a validation group).
 */
export function defaultOpenForParsedCollapsible(
  mismatchFieldEntry,
  defaultSectionOpen,
) {
  const section = mismatchFieldEntry?.section;
  const wantsExplainer =
    section != null && sectionWantsMismatchExplanation(section);
  if (wantsExplainer) return true;
  return defaultSectionOpen;
}

/**
 * Root / nested paths that should stay numeric (API + validation). Uses validation `kind` so
 * `monthly_usage` is a number for gas/fuel but an object for electricity.
 */
export function isParsedBillNumericScalarPath(path, validationKind) {
  if (!path?.length) return false;
  const key = path[path.length - 1];
  const parent = path.length >= 2 ? path[path.length - 2] : null;
  const kn = String(validationKind ?? "").toLowerCase();

  const rootMoney = new Set([
    "sales_tax",
    "late_fees",
    "fixed_fees",
    "total_current_charges",
    "total_demand_use_kw",
    "total_demand_use_kva",
    "power_factor",
    "total_usage_charges",
    "usage",
  ]);

  if (path.length === 1 && rootMoney.has(key)) return true;
  if (
    path.length === 1 &&
    key === "monthly_usage" &&
    (kn === "gas" || kn === "fuel")
  ) {
    return true;
  }
  if (
    parent === "monthly_usage" &&
    ["on_peak", "off_peak", "total"].includes(key)
  ) {
    return true;
  }
  if (parent === "costs" && ["supply", "sewer"].includes(key)) {
    return true;
  }
  return false;
}

/** Empty input → null; otherwise finite number or null if invalid. */
export function parsedBillNumberInputFromRaw(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

/** Value shown in type="number" (coerce string amounts from bad parses). */
export function displayForNumericParsedField(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string") {
    const t = value.trim();
    if (t === "") return "";
    if (/^-?\d+(\.\d+)?([eE][+-]?\d+)?$/.test(t)) {
      const n = Number(t);
      if (Number.isFinite(n)) return n;
    }
  }
  return "";
}


/** Parent object for a key path (path includes the key as last segment). */
export function getParentObject(root, pathToEntry) {
  if (!pathToEntry?.length) return null;
  const parentPath = pathToEntry.slice(0, -1);
  let ref = root;
  for (const k of parentPath) {
    if (ref == null || typeof ref !== "object") return null;
    ref = ref[k];
  }
  return ref && typeof ref === "object" && !Array.isArray(ref) ? ref : null;
}

/** Value at `path` (path includes the leaf key). */
export function getValueAtPath(root, path) {
  if (!path?.length || root == null) return undefined;
  let ref = root;
  for (const k of path) {
    if (ref == null || typeof ref !== "object") return undefined;
    ref = ref[k];
  }
  return ref;
}

/** Top-level `parsed_bill` key — name/remove/add-at-root are locked; values & value type stay editable. */
export function isParsedBillRootPath(path) {
  return Array.isArray(path) && path.length === 1;
}

export function parsedFieldKeyLabel(key) {
  return String(key).replaceAll("_", " ");
}

/** Billing-period dates: root order + special date inputs (single source of truth). */
export const BILLING_PERIOD_ROOT_KEYS = [
  "billing_period_start_date",
  "billing_period_end_date",
];

/** Root of `parsed_bill` only: preferred key order regardless of JSON key order. */
export const ROOT_KEYS = [...BILLING_PERIOD_ROOT_KEYS, "unit"];

/** Shown only in grouped sections / validation; keep in JSON but omit from root field list. */
export const PARSED_VERIFY_HIDDEN_ROOT_KEYS = new Set([
  "sub_total_supply_charges",
  "sub_total_delivery_charges",
  "sub_total_other_charges",
]);

export const BILLING_PERIOD_DATE_KEYS = new Set(BILLING_PERIOD_ROOT_KEYS);

export function isBillingPeriodDateKey(key) {
  return BILLING_PERIOD_DATE_KEYS.has(String(key));
}

/**
 * Scalar / null cells, plus **empty** `{}` anywhere (e.g. `delivery_charges.kva` when the model
 * sent an object bucket with no line items) so users can switch to text/number in the edit modal.
 * Non-empty objects stay in the tree / line-item editors until emptied.
 */
export function fieldAllowsParsedBillValueTypeChange(_path, value) {
  if (
    value &&
    typeof value === "object" &&
    !Array.isArray(value) &&
    Object.keys(value).length === 0
  ) {
    return true;
  }
  if (value === null || value === undefined) return true;
  const t = typeof value;
  return t === "string" || t === "number" || t === "boolean";
}

/** Matches add-field modes for the edit-modal value type control. */
export function inferEditModalValueMode(value) {
  if (value === null || value === undefined) return "text";
  if (typeof value === "number") return "number";
  if (typeof value === "boolean") return "text";
  if (typeof value === "string") return "text";
  if (
    value &&
    typeof value === "object" &&
    !Array.isArray(value) &&
    Object.keys(value).length === 0
  ) {
    return "json";
  }
  return "text";
}

export function emptyValueForEditMode(mode) {
  switch (mode) {
    case "number":
      return 0;
    case "json":
      return {};
    case "text":
    default:
      return "";
  }
}

export function isBillingPeriodValueMissing(value) {
  if (value === null || value === undefined) return true;
  if (typeof value === "string" && value.trim() === "") return true;
  return false;
}

/** Keep MM/DD/YYYY as text; do not use parseScalarFromInput (e.g. "0" → number breaks typing). */
export function billingPeriodDateFromInput(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return null;
  return t;
}

export const BILLING_DATE_MISSING_ROW =
  `${PARSED_FIELD_ROW_OUTER} rounded-lg border border-red-300 bg-red-50/40`;
export const BILLING_DATE_MISSING_INPUT = `${PARSED_TEXT_INPUT} border-red-400 bg-red-50`;

export function orderedParsedBillRootEntries(obj) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
    return Object.entries(obj || {});
  }
  const keys = Object.keys(obj);
  const head = ROOT_KEYS.filter((k) => keys.includes(k));
  const tail = keys.filter(
    (k) =>
      !ROOT_KEYS.includes(k) &&
      !PARSED_VERIFY_HIDDEN_ROOT_KEYS.has(k),
  );
  return [...head, ...tail].map((k) => [k, obj[k]]);
}

export function getMismatchFieldEntryForPath(pathSegments, mismatchFieldConfig) {
  if (!mismatchFieldConfig || pathSegments?.length !== 1) return null;
  const key = pathSegments[0];
  const sectionForKey = {
    supply_charges: "supply",
    delivery_charges: "delivery",
    other_charges: "other",
  };
  const preferred = sectionForKey[key];
  if (preferred && mismatchFieldConfig[preferred]) {
    const entry = mismatchFieldConfig[preferred];
    if (entry.paths?.includes(key)) return entry;
  }
  for (const entry of Object.values(mismatchFieldConfig)) {
    if (entry.paths?.includes(key)) {
      return entry;
    }
  }
  return null;
}

/** Which validation section a root field belongs to (electricity: total only; others may use supply/delivery/other). */
export function validationSectionKeyForRootField(key, kind) {
  const k = String(key);
  const kn = String(kind ?? "").toLowerCase();
  if (kn === "electricity") {
    if (
      k === "total_current_charges" ||
      k === "supply_charges" ||
      k === "delivery_charges" ||
      k === "other_charges" ||
      k === "sales_tax" ||
      k === "late_fees" ||
      k === "fixed_fees"
    ) {
      return "total";
    }
    return null;
  }
  if (kn === "gas" || kn === "fuel") {
    if (
      k === "total_current_charges" ||
      k === "total_usage_charges" ||
      k === "sales_tax" ||
      k === "late_fees" ||
      k === "other_charges"
    ) {
      return "total";
    }
    return null;
  }
  if (kn === "water") {
    if (
      k === "total_current_charges" ||
      k === "costs" ||
      k === "sales_tax" ||
      k === "late_fees" ||
      k === "other_charges"
    ) {
      return "total";
    }
    return null;
  }
  return null;
}

export function confidenceForValidationSection(validation, sectionKey) {
  if (!validation?.sections || !sectionKey) return null;
  const s = validation.sections[sectionKey];
  if (!s || typeof s !== "object") return null;
  return asSectionConfidence(s.confidence);
}

/** Red row/input when this section is not fully confident (or data missing). */
export function mismatchHighlightForSectionConfidence(confidence) {
  if (asSectionConfidence(confidence) == null) {
    return PARSED_MISMATCH_HIGHLIGHT_RED;
  }
  return confidenceUiShows100Percent(confidence)
    ? PARSED_MISMATCH_HIGHLIGHT_NEUTRAL
    : PARSED_MISMATCH_HIGHLIGHT_RED;
}

export function highlightForRootField(validation, key, kind, mismatchEntry) {
  if (!validation) {
    return PARSED_MISMATCH_HIGHLIGHT_NEUTRAL;
  }
  const sk = validationSectionKeyForRootField(key, kind);
  if (sk != null) {
    return mismatchHighlightForSectionConfidence(
      confidenceForValidationSection(validation, sk),
    );
  }
  if (mismatchEntry) {
    return mismatchHighlightForSectionConfidence(
      confidenceForValidationSection(validation, mismatchEntry.sectionKey),
    );
  }
  return PARSED_MISMATCH_HIGHLIGHT_NEUTRAL;
}

export const EDIT_FIELD_MODAL_CONTROL =
  "box-border w-full rounded border border-zinc-300 bg-white px-3 py-2 text-base";
