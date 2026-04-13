"use client";

/**
 * Editable tree for `bill.parsed_bill`. Paths are key segments from the JSON root.
 * `updateField(..., undefined)` removes a key; `renameKey` renames the last segment of a path.
 */

import { useEffect, useMemo, useState } from "react";
import CollapsibleSection from "../CollapsibleSection";
import ConfirmActionModal from "../ConfirmActionModal";

/** Matches row rhythm for scalars and nested `CollapsibleSection` wrappers at any depth. */
const PARSED_FIELD_ROW_OUTER =
  "min-w-0 border-b border-darker_foregrund/25 py-2.5 last:border-b-0";

const PARSED_COUNT_BADGE =
  "inline-flex h-6 items-center rounded-full bg-white/5 px-2 text-[11px] font-semibold leading-none text-text_color/70";

const PARSED_MODAL_OVERLAY =
  "fixed inset-0 z-[10010] flex items-center justify-center bg-black/60 p-4";

const PARSED_MODAL_PANEL =
  "w-full max-w-lg rounded-xl bg-white p-6 text-black shadow-lg";

function sectionNeedsAttention(section) {
  if (!section || typeof section !== "object") return false;
  const status = section.status;
  return status === "missing" || status === "warn" || status === "fail";
}

/** Lowercase; if API sends `unknown`, fall back to classified bill type name (e.g. GAS → gas). */
function coalesceParsedBillKind(validationKind, billTypeName) {
  let k = String(validationKind ?? "").toLowerCase();
  if (k && k !== "unknown") return k;
  const fb = String(billTypeName ?? "").toLowerCase();
  if (["electricity", "gas", "fuel", "water"].includes(fb)) return fb;
  return k || "unknown";
}

/**
 * Gas / fuel / water only have a `total` validation section. When it fails, show the long
 * mismatch copy on one anchor row only (see `singleTotalValidationMismatchAnchorKey`).
 */
function gasWaterFuelWaterSingleTotalMismatchActive(validation, billTypeName) {
  if (!validation?.sections) return false;
  const k = coalesceParsedBillKind(validation?.kind, billTypeName);
  if (k !== "gas" && k !== "fuel" && k !== "water") return false;
  return sectionWantsMismatchExplanation(validation.sections.total);
}

function showFieldLevelMismatchExplainer(
  mismatchEntry,
  consolidateSingleTotalSection,
  pathSegments,
  singleTotalMessageAnchorKey,
) {
  if (!mismatchEntry) return false;
  if (!consolidateSingleTotalSection) return true;
  if (mismatchEntry.sectionKey !== "total") return true;
  const anchor = singleTotalMessageAnchorKey || "total_current_charges";
  return (
    Array.isArray(pathSegments) &&
    pathSegments.length === 1 &&
    String(pathSegments[0]) === anchor
  );
}

/** Coerce API `confidence` to a finite number in [0, 1], or null. */
function asSectionConfidence(raw) {
  if (raw == null || raw === "") return null;
  const n = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(n)) return null;
  return Math.min(1, Math.max(0, n));
}

/** True when the UI would show 100% (must match row tinting vs `confidencePercentLabel`). */
function confidenceUiShows100Percent(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return false;
  return Math.round(x * 100) >= 100;
}

/**
 * When to attach mismatch copy / field wiring — same cases as red row tint
 * (`mismatchHighlightForSectionConfidence`). Status can be `ok` for small
 * deltas while confidence still rounds below 100% in the UI.
 */
function sectionWantsMismatchExplanation(section) {
  if (!section || typeof section !== "object") return false;
  if (sectionNeedsAttention(section)) return true;
  if (section.status === "ok" && section.confidence != null) {
    return !confidenceUiShows100Percent(section.confidence);
  }
  return false;
}

function parsedValidationBadgeClass(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return "";
  if (x < 0.5) return "rounded-md bg-red-100 px-2 py-0.5 font-semibold text-red-800";
  if (x < 0.8) return "rounded-md bg-amber-100 px-2 py-0.5 font-semibold text-amber-900";
  return "rounded-md bg-green-100 px-2 py-0.5 font-semibold text-green-900";
}

function confidencePercentLabel(confidence) {
  const x = asSectionConfidence(confidence);
  if (x == null) return "";
  return `${Math.round(x * 100)}%`;
}

function buildMismatchFieldConfig(validation, billTypeName) {
  const sections = validation?.sections || {};
  const kind = coalesceParsedBillKind(validation?.kind, billTypeName);
  const config = {};

  const addSection = (sectionKey, paths) => {
    const section = sections?.[sectionKey];
    if (!section || !sectionWantsMismatchExplanation(section)) return;
    config[sectionKey] = { sectionKey, section, paths };
  };

  // Tie UI to charge groupings (subtotals stay in JSON but are hidden at root).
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

function formatMismatchAmount(n) {
  if (typeof n !== "number" || !Number.isFinite(n)) return "—";
  return `$${n.toFixed(2)}`;
}

/** Appended to total-section mismatch lines (all bill kinds). */
const MISMATCH_TOTAL_CURRENT_NOTE = " NOTE: total_current_charges may be wrong.";
/** Appended to electricity supply/delivery/other subtotal mismatch lines. */
const MISMATCH_ELECTRIC_SUBTOTAL_NOTE = " NOTE: Extracted subtotals may be wrong.";

function mismatchMessageForSection(sectionKey, section, validationKind) {
  if (!section) return "";
  const sumLabel = formatMismatchAmount(section.actual);
  const subtotalLabel = formatMismatchAmount(section.expected);
  const vk = String(validationKind ?? "").toLowerCase();
  if (sectionKey === "total") {
    if (vk === "gas" || vk === "fuel") {
      return `Sum of usage charges, other charges, sales tax, and late fees (${sumLabel}) does not match total current charges (${subtotalLabel}).${MISMATCH_TOTAL_CURRENT_NOTE}`;
    }
    if (vk === "water") {
      return `Sum of water costs, other charges, sales tax, and late fees (${sumLabel}) does not match total current charges (${subtotalLabel}).${MISMATCH_TOTAL_CURRENT_NOTE}`;
    }
    return `Calculated total (${sumLabel}) does not match total current charges (${subtotalLabel}).${MISMATCH_TOTAL_CURRENT_NOTE}`;
  }
  if (sectionKey === "supply") {
    if (vk === "electricity") {
      return `Total of supply items (${sumLabel}) does not match the supply subtotal (${subtotalLabel}).${MISMATCH_ELECTRIC_SUBTOTAL_NOTE}`;
    }
    return `Total of supply items (${sumLabel}) does not match the supply subtotal (${subtotalLabel}).`;
  }
  if (sectionKey === "delivery") {
    if (vk === "electricity") {
      return `Total of delivery items (${sumLabel}) does not match the delivery subtotal (${subtotalLabel}).${MISMATCH_ELECTRIC_SUBTOTAL_NOTE}`;
    }
    return `Total of delivery items (${sumLabel}) does not match the delivery subtotal (${subtotalLabel}).`;
  }
  if (sectionKey === "other") {
    if (vk === "electricity") {
      return `Total of other line items, sales tax, and late fees (${sumLabel}) does not match the other subtotal (${subtotalLabel}).${MISMATCH_ELECTRIC_SUBTOTAL_NOTE}`;
    }
    return `Total of other charges (${sumLabel}) does not match the other subtotal (${subtotalLabel}).`;
  }
  return `Total (${sumLabel}) does not match subtotal (${subtotalLabel}).`;
}

/** Key / Type / Value row in the add-field modal: same visual height for input vs native select. */
const ADD_MODAL_CONTROL =
  "box-border h-10 min-h-[2.5rem] w-full rounded border border-zinc-300 bg-white px-3 text-base leading-normal text-black";

const PARSED_TEXT_INPUT =
  "box-border w-full min-w-0 max-w-full rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black";

/** Parsed confidence Info header row — not tinted with mismatch red/green. */
const PARSED_CONFIDENCE_SUMMARY_STRIP =
  "mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-darker_foregrund/25 bg-foreground/10 px-4 py-3.5 text-sm text-text_color/90 sm:px-5 sm:py-4";

const PARSED_MISMATCH_HIGHLIGHT_RED = {
  row:
    "min-w-0 border-b border-darker_foregrund/25 py-3.5 last:border-b-0 rounded-lg border border-red-300 bg-red-50/40 px-3 sm:px-4",
  input: `${PARSED_TEXT_INPUT} border-red-500 bg-red-50/60 px-3.5 py-3 sm:px-4`,
  inlineMessage: "mb-2 mt-0.5 text-xs leading-relaxed text-red-900",
  sectionShell:
    "border-red-500 bg-red-50/30 p-1 shadow-sm shadow-red-900/15 sm:p-1.5",
  sectionBanner:
    "mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-xs leading-relaxed text-red-950 sm:px-4 sm:py-3",
};

const PARSED_MISMATCH_HIGHLIGHT_NEUTRAL = {
  row: PARSED_FIELD_ROW_OUTER,
  input: PARSED_TEXT_INPUT,
  inlineMessage: "mb-2 mt-0.5 text-xs leading-relaxed text-text_color/80",
  sectionShell: "bg-foreground/25 p-1 sm:p-1.5",
  sectionBanner:
    "mb-3 rounded-lg border border-darker_foregrund/30 bg-foreground/10 px-3 py-2.5 text-xs leading-relaxed text-text_color/90 sm:px-4 sm:py-3",
};

/** Flat maps whose keys look like utility line descriptors (not generic nested objects). */
function isChargeStyleLineItemMap(value, fieldKey) {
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
  if (keys.some((k) => k.includes("kWh") || k.includes("KW") || k.includes("$"))) {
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
 * Schema dict/object fields may be null in JSON; treat as {} in the UI so users can add keys
 * (updateBillField in parsedHumanVerify materializes {} along the path when setting nested values).
 */
function shouldTreatNullAsEmptyDict(path, validationKind) {
  if (!path?.length) return false;
  const kn = String(validationKind ?? "").toLowerCase();
  const key = path[path.length - 1];
  const parent = path.length >= 2 ? path[path.length - 2] : null;

  if (path.length === 1) {
    if (key === "other_charges") return true;
    if (key === "costs" && kn === "water") return true;
    if (kn === "electricity") {
      if (key === "supply_charges" || key === "delivery_charges") return true;
      if (key === "monthly_usage") return true;
    }
    return false;
  }

  if (path.length === 2 && kn === "electricity") {
    if (parent === "supply_charges" || parent === "delivery_charges") {
      if (key === "kWh" || key === "kW" || key === "kVA") return true;
    }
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
function defaultOpenForParsedCollapsible(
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
function isParsedBillNumericScalarPath(path, validationKind) {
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
function parsedBillNumberInputFromRaw(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

/** Value shown in type="number" (coerce string amounts from bad parses). */
function displayForNumericParsedField(value) {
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

function PencilIcon({ className }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden
    >
      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
    </svg>
  );
}

/** Parent object for a key path (path includes the key as last segment). */
function getParentObject(root, pathToEntry) {
  if (!pathToEntry?.length) return null;
  const parentPath = pathToEntry.slice(0, -1);
  let ref = root;
  for (const k of parentPath) {
    if (ref == null || typeof ref !== "object") return null;
    ref = ref[k];
  }
  return ref && typeof ref === "object" && !Array.isArray(ref) ? ref : null;
}

function parsedFieldKeyLabel(key) {
  return String(key).replaceAll("_", " ");
}

/** Root of `parsed_bill` only: billing period first so UI matches prompts regardless of JSON key order. */
const BILLING_PERIOD_KEYS_FIRST = [
  "billing_period_start_date",
  "billing_period_end_date",
];

/** Shown only in grouped sections / validation; keep in JSON but omit from root field list. */
const PARSED_VERIFY_HIDDEN_ROOT_KEYS = new Set([
  "sub_total_supply_charges",
  "sub_total_delivery_charges",
  "sub_total_other_charges",
]);

const BILLING_PERIOD_DATE_KEYS = new Set(BILLING_PERIOD_KEYS_FIRST);

function isBillingPeriodDateKey(key) {
  return BILLING_PERIOD_DATE_KEYS.has(String(key));
}

function isBillingPeriodValueMissing(value) {
  if (value === null || value === undefined) return true;
  if (typeof value === "string" && value.trim() === "") return true;
  return false;
}

/** Keep MM/DD/YYYY as text; do not use parseScalarFromInput (e.g. "0" → number breaks typing). */
function billingPeriodDateFromInput(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return null;
  return t;
}

const BILLING_DATE_MISSING_ROW =
  `${PARSED_FIELD_ROW_OUTER} rounded-lg border border-red-300 bg-red-50/40`;
const BILLING_DATE_MISSING_INPUT = `${PARSED_TEXT_INPUT} border-red-400 bg-red-50`;

function orderedParsedBillRootEntries(obj) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
    return Object.entries(obj || {});
  }
  const keys = Object.keys(obj);
  const head = BILLING_PERIOD_KEYS_FIRST.filter((k) => keys.includes(k));
  const tail = keys.filter(
    (k) =>
      !BILLING_PERIOD_KEYS_FIRST.includes(k) &&
      !PARSED_VERIFY_HIDDEN_ROOT_KEYS.has(k),
  );
  return [...head, ...tail].map((k) => [k, obj[k]]);
}

/** Object-typed root keys: if missing from JSON, inject null so the editor can show them. */
function dictRootKeysToEnsurePresent(validationKind) {
  const kn = String(validationKind ?? "").toLowerCase();
  if (kn === "electricity") {
    return [
      "monthly_usage",
      "supply_charges",
      "delivery_charges",
      "other_charges",
    ];
  }
  if (kn === "gas" || kn === "fuel") {
    return ["other_charges"];
  }
  if (kn === "water") {
    return ["costs", "other_charges"];
  }
  if (kn === "unknown") {
    return ["other_charges"];
  }
  return [];
}

function ensureDictRootKeysForEdit(base, validationKind) {
  if (!base || typeof base !== "object" || Array.isArray(base)) return;
  for (const k of dictRootKeysToEnsurePresent(validationKind)) {
    if (!(k in base)) {
      base[k] = null;
    }
  }
}

function rootDisplayEntriesForEdit(rawRoot, validationKind) {
  if (!rawRoot || typeof rawRoot !== "object" || Array.isArray(rawRoot)) {
    return orderedParsedBillRootEntries(rawRoot);
  }
  const base = { ...rawRoot };
  for (const k of BILLING_PERIOD_KEYS_FIRST) {
    if (!(k in base)) {
      base[k] = null;
    }
  }
  ensureDictRootKeysForEdit(base, validationKind);
  return orderedParsedBillRootEntries(base);
}

function getMismatchFieldEntryForPath(pathSegments, mismatchFieldConfig) {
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

/** Which validation section (supply / delivery / other / total) a root field belongs to. */
function validationSectionKeyForRootField(key, kind) {
  const k = String(key);
  const kn = String(kind ?? "").toLowerCase();
  if (kn === "electricity") {
    if (k === "supply_charges") return "supply";
    if (k === "delivery_charges") return "delivery";
    if (k === "other_charges" || k === "sales_tax" || k === "late_fees") {
      return "other";
    }
    if (k === "fixed_fees" || k === "total_current_charges") return "total";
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

function confidenceForValidationSection(validation, sectionKey) {
  if (!validation?.sections || !sectionKey) return null;
  const s = validation.sections[sectionKey];
  if (!s || typeof s !== "object") return null;
  return asSectionConfidence(s.confidence);
}

/** Red row/input when this section is not fully confident (or data missing). */
function mismatchHighlightForSectionConfidence(confidence) {
  if (asSectionConfidence(confidence) == null) {
    return PARSED_MISMATCH_HIGHLIGHT_RED;
  }
  return confidenceUiShows100Percent(confidence)
    ? PARSED_MISMATCH_HIGHLIGHT_NEUTRAL
    : PARSED_MISMATCH_HIGHLIGHT_RED;
}

function highlightForRootField(validation, key, kind, mismatchEntry) {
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

function ParsedFieldConfidenceBadge({ confidence }) {
  if (asSectionConfidence(confidence) == null) {
    return (
      <span
        className="shrink-0 rounded-md bg-zinc-100 px-2 py-0.5 text-[11px] font-semibold text-zinc-700"
        title="No confidence score (missing subtotal or line items)"
      >
        —
      </span>
    );
  }
  return (
    <span
      className={`shrink-0 text-[11px] ${parsedValidationBadgeClass(confidence)}`}
      title="Confidence for this validation group"
    >
      {confidencePercentLabel(confidence)}
    </span>
  );
}

function ParsedConfidenceInfoIconButton({ onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-darker_foregrund/40 bg-foreground/20 text-text_color hover:bg-foreground/35"
      aria-label="How parsed confidence is calculated"
      title="How parsed confidence is calculated"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden
      >
        <circle cx="12" cy="12" r="10" />
        <path d="M12 16v-4M12 8h.01" />
      </svg>
    </button>
  );
}

/** Matches `compute_parsed_bill_validation` in backend/core/parsed_bill_validation.py */
function ParsedConfidenceInfoModalBody({ utilityKind }) {
  const kind = String(utilityKind || "unknown").toLowerCase();

  const electricityRules = (
    <>
      <p className="font-semibold text-black">Electricity</p>
      <p>
        We sum each charge section and compare it to the matching subtotal. The
        parse prompt excludes fixed fees from supply/delivery—put them in{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          fixed_fees
        </code>{" "}
        for the total check. NOTE: Extracted subtotals may be wrong. NOTE:{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          total_current_charges
        </code>{" "}
        may be wrong even when line items look right.
      </p>
      <ul className="ml-4 list-disc space-y-1">
        <li>
          <strong>Supply</strong> —{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            supply_charges
          </code>{" "}
          vs{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            sub_total_supply_charges
          </code>
        </li>
        <li>
          <strong>Delivery</strong> —{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            delivery_charges
          </code>{" "}
          vs{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            sub_total_delivery_charges
          </code>
        </li>
        <li>
          <strong>Other</strong> —{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            other_charges
          </code>{" "}
          + <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">sales_tax</code> +{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">late_fees</code> vs{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            sub_total_other_charges
          </code>
        </li>
        <li>
          <strong>Total</strong> — supply + delivery + other +{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            fixed_fees
          </code>{" "}
          vs{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            total_current_charges
          </code>
        </li>
      </ul>
    </>
  );

  const gasFuelRules = (
    <>
      <p className="font-semibold text-black">Gas / fuel</p>
      <p>One total check. We sum the parts below (each included when present) and compare to the amount on the bill:</p>
      <ul className="ml-4 list-disc space-y-2">
        <li>
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            total_usage_charges
          </code>
        </li>
        <li>
          All numeric line items under{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            other_charges
          </code>
        </li>
        <li>
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            sales_tax
          </code>
        </li>
        <li>
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            late_fees
          </code>
        </li>
      </ul>
      <p>
        Compared to{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          total_current_charges
        </code>
        . Mismatch text appears on that row. NOTE:{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          total_current_charges
        </code>{" "}
        may be wrong.
      </p>
    </>
  );

  const waterRules = (
    <>
      <p className="font-semibold text-black">Water</p>
      <p>
        One total check. We sum the parts below (each included when present) and
        compare to the amount on the bill:
      </p>
      <ul className="ml-4 list-disc space-y-2">
        <li>
          All numeric line items under{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            costs
          </code>
        </li>
        <li>
          All numeric line items under{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            other_charges
          </code>
        </li>
        <li>
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            sales_tax
          </code>
        </li>
        <li>
          <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
            late_fees
          </code>
        </li>
      </ul>
      <p>
        Compared to{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          total_current_charges
        </code>
        . Mismatch text appears on that row. NOTE:{" "}
        <code className="rounded bg-zinc-100 px-1 py-0.5 text-[13px]">
          total_current_charges
        </code>{" "}
        may be wrong.
      </p>
    </>
  );

  return (
    <div className="space-y-3 text-sm leading-relaxed text-black/80">
      <p>
        We do not check every parsed field for confidence—only the amounts that
        feed the validation rules for this bill type (below).
      </p>
      {kind === "electricity" ? (
        electricityRules
      ) : kind === "gas" || kind === "fuel" ? (
        gasFuelRules
      ) : kind === "water" ? (
        waterRules
      ) : (
        <p>
          Validation rules depend on utility type (electricity, gas, fuel, or
          water). This bill is not classified as one of those types, or
          validation data is not available yet.
        </p>
      )}

      <p className="border-t border-zinc-200 pt-3">
        When both sides of a check are present and match to the{" "}
        <strong>cent</strong>, that section scores <strong>100%</strong>. If
        either side is missing, fields in that group show a dash (—)
        instead of a percentage.
      </p>
      <p>
        If the numbers differ, we use the <strong>relative gap</strong> between
        them. Very small gaps count as fine; larger gaps lower the score on a
        smooth curve (roughly, a 5% relative gap maps toward the low end).
      </p>
      <p>
        The percentage on a field is the score for{" "}
        <strong>its validation group</strong>, so fields in the same group
        show the same value.
      </p>
    </div>
  );
}

function RemoveXButton({ path, ariaLabel = "Remove", size = "md", onRemove }) {
  return (
    <button
      type="button"
      aria-label={ariaLabel}
      title="Remove"
      className={
        size === "sm"
          ? "inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-white/10 text-[15px] font-light leading-none text-text_color hover:bg-white/20"
          : "inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-white/10 text-base font-light leading-none text-text_color hover:bg-white/20"
      }
      onClick={() => onRemove(path)}
    >
      ×
    </button>
  );
}

function AddFieldPseudoRow({ path, compact, onOpenAdd }) {
  return (
    <button
      type="button"
      className={
        compact
          ? "mb-3 w-full rounded-lg border border-darker_foregrund/25 bg-foreground/10 px-3 py-2 text-left hover:bg-foreground/15"
          : "mb-3 w-full rounded-xl border border-darker_foregrund/30 bg-foreground/10 px-4 py-3 text-left hover:bg-foreground/15"
      }
      onClick={() => onOpenAdd(path)}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="min-w-0">
          {compact ? (
            <span className="text-sm font-semibold text-text_color/90">
              Add field
            </span>
          ) : (
            <>
              <div className="text-sm font-semibold text-text_color/90">
                {"{ ... }"} Add field
              </div>
              <div className="mt-1 text-xs text-text_color/60">
                Insert a new key/value into the JSON
              </div>
            </>
          )}
        </div>
        <span className="inline-flex h-7 w-8 shrink-0 items-center justify-center rounded-lg bg-white/10 text-base font-bold text-text_color sm:h-8">
          +
        </span>
      </div>
    </button>
  );
}

function RenameKeyButton({ path, size = "md", canRename, onOpenRename }) {
  if (!canRename) return null;
  const sm =
    "inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-white/10 text-text_color/90 hover:bg-white/20";
  const md =
    "inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-white/10 text-text_color/90 hover:bg-white/20";
  return (
    <button
      type="button"
      aria-label="Rename key"
      title="Rename key"
      className={size === "sm" ? sm : md}
      onClick={() => onOpenRename(path)}
    >
      <PencilIcon className="opacity-90" />
    </button>
  );
}

/** Pencil + remove for nested object section headers (aligned `sm` controls). */
function ParsedCollapsibleToolbar({ path, canRename, onOpenRename, onRemove }) {
  return (
    <div className="flex h-6 items-center gap-1.5">
      <RenameKeyButton
        path={path}
        size="sm"
        canRename={canRename}
        onOpenRename={onOpenRename}
      />
      <RemoveXButton
        path={path}
        ariaLabel="Remove section"
        size="sm"
        onRemove={onRemove}
      />
    </div>
  );
}

function KeyLabelRow({
  path,
  displayKey,
  raw = false,
  rowClassName = "mb-1.5",
  children,
  canRename,
  onOpenRename,
}) {
  return (
    <>
      <div
        className={`flex min-w-0 items-center justify-between gap-2 ${rowClassName}`}
      >
        <div className="flex min-w-0 flex-1 items-center gap-1.5">
          <label
            className={
              raw
                ? "block min-w-0 flex-1 break-words text-sm text-text_color/80"
                : "block min-w-0 flex-1 break-words text-sm font-medium capitalize text-text_color/90"
            }
            title={String(displayKey)}
          >
            {raw ? displayKey : parsedFieldKeyLabel(displayKey)}
          </label>
          <RenameKeyButton
            path={path}
            canRename={canRename}
            onOpenRename={onOpenRename}
          />
        </div>
        {children}
      </div>
    </>
  );
}

function FieldCountBadge({ children }) {
  return <span className={PARSED_COUNT_BADGE}>{children}</span>;
}

export default function ParsedEditForm({
  json_data,
  pdfindex,
  subPDFindex,
  updateField,
  renameKey,
}) {
  const [openByPath, setOpenByPath] = useState({});
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [addModalPath, setAddModalPath] = useState([]);
  const [addKey, setAddKey] = useState("");
  const [addMode, setAddMode] = useState("string");
  const [addValue, setAddValue] = useState("");
  const [addError, setAddError] = useState("");
  const [parsedConfidenceInfoOpen, setParsedConfidenceInfoOpen] =
    useState(false);

  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [deletePath, setDeletePath] = useState(null);

  const [renameModalOpen, setRenameModalOpen] = useState(false);
  const [renamePath, setRenamePath] = useState(null);
  const [renameDraft, setRenameDraft] = useState("");
  const [renameError, setRenameError] = useState("");

  const defaultSectionOpen = false;

  const setPathOpen = (pathKey, defaultOpen, updater) => {
    setOpenByPath((prev) => {
      const current = prev[pathKey] ?? defaultOpen;
      const next = typeof updater === "function" ? updater(current) : updater;
      if (current === next) return prev;
      return { ...prev, [pathKey]: next };
    });
  };

  useEffect(() => {
    setOpenByPath({});
  }, [pdfindex, subPDFindex]);

  useEffect(() => {
    if (!parsedConfidenceInfoOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") setParsedConfidenceInfoOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [parsedConfidenceInfoOpen]);

  const bill = useMemo(() => {
    if (pdfindex == null || subPDFindex == null) return null;
    const pdfID = Object.keys(json_data.data)[pdfindex];
    const billID = Object.keys(json_data.data[pdfID].bills)[subPDFindex];
    return json_data.data[pdfID].bills[billID] ?? null;
  }, [json_data, pdfindex, subPDFindex]);

  const parsedBillRoot = useMemo(() => bill?.parsed_bill ?? null, [bill]);

  const parsedBillValidation = useMemo(
    () => bill?.parsed_bill_validation ?? null,
    [bill],
  );

  const effectiveParsedBillKind = useMemo(
    () =>
      coalesceParsedBillKind(
        parsedBillValidation?.kind,
        bill?.bill_type?.name,
      ),
    [parsedBillValidation?.kind, bill?.bill_type?.name],
  );

  const mismatchFieldConfig = useMemo(
    () => buildMismatchFieldConfig(parsedBillValidation, bill?.bill_type?.name),
    [parsedBillValidation, bill?.bill_type?.name],
  );

  const consolidateGasWaterFuelTotalMismatchMessage = useMemo(
    () =>
      gasWaterFuelWaterSingleTotalMismatchActive(
        parsedBillValidation,
        bill?.bill_type?.name,
      ),
    [parsedBillValidation, bill?.bill_type?.name],
  );

  /** Gas / water / fuel: long total mismatch copy only on this root key (not usage/other). */
  const singleTotalValidationMismatchAnchorKey = "total_current_charges";

  const handleChange = (path, value) => {
    updateField(pdfindex, subPDFindex, path, value);
  };

  /** Free-form input when editing a null (or clearing back to null). */
  const parseScalarFromInput = (raw) => {
    if (raw.trim() === "") return null;
    const t = raw.trim();
    if (t === "true") return true;
    if (t === "false") return false;
    if (t === "null") return null;
    const n = Number(t);
    if (
      t !== "" &&
      !Number.isNaN(n) &&
      /^-?\d+(\.\d+)?([eE][+-]?\d+)?$/.test(t)
    )
      return n;
    return raw;
  };

  const coerceValue = (raw, mode) => {
    switch (mode) {
      case "number": {
        const n = Number(raw);
        return Number.isFinite(n) ? n : null;
      }
      case "boolean":
        return raw === "true";
      case "null":
        return null;
      case "json":
        return raw ? JSON.parse(raw) : null;
      case "string":
      default:
        return raw ?? "";
    }
  };

  const openAddModal = (path) => {
    setAddModalPath(path);
    setAddKey("");
    setAddMode("string");
    setAddValue("");
    setAddError("");
    setAddModalOpen(true);
  };

  const requestDelete = (path) => {
    setDeletePath(path);
    setDeleteConfirmOpen(true);
  };

  const openRenameModal = (path) => {
    if (!renameKey || !path?.length) return;
    const oldKey = path[path.length - 1];
    setRenamePath(path);
    setRenameDraft(String(oldKey));
    setRenameError("");
    setRenameModalOpen(true);
  };

  const canRename = Boolean(renameKey);

  const applyRename = () => {
    if (!renameKey || !renamePath?.length) return;
    const trimmed = String(renameDraft ?? "").trim();
    if (!trimmed) {
      setRenameError("Key name is required.");
      return;
    }
    const oldKey = renamePath[renamePath.length - 1];
    if (trimmed === String(oldKey)) {
      setRenameModalOpen(false);
      setRenamePath(null);
      return;
    }
    const parent = getParentObject(parsedBillRoot, renamePath);
    if (parent && trimmed in parent && trimmed !== String(oldKey)) {
      setRenameError("A field with this name already exists.");
      return;
    }
    renameKey(renamePath, trimmed);
    setRenameModalOpen(false);
    setRenamePath(null);
    setRenameError("");
  };

  const renderInlineObjectSection = (currentPath, key, value, pathKey, level) => {
    const entries = Object.entries(value || {});
    return (
      <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
        <KeyLabelRow
          path={currentPath}
          displayKey={key}
          canRename={canRename}
          onOpenRename={openRenameModal}
        >
          <RemoveXButton
            path={currentPath}
            ariaLabel="Remove section"
            onRemove={requestDelete}
          />
        </KeyLabelRow>

        <div className="min-w-0 rounded-lg border border-darker_foregrund/25 bg-foreground/10 p-3">
          <AddFieldPseudoRow
            path={currentPath}
            compact
            onOpenAdd={openAddModal}
          />
          {entries.length ? (
            <div className="min-w-0 space-y-0">
              {renderObject(value, currentPath, level + 1)}
            </div>
          ) : (
            <p className="text-sm text-text_color/60">No fields</p>
          )}
        </div>
      </div>
    );
  };

  const renderObject = (obj, path = [], level = 1) => {
    const entries =
      path.length === 0
        ? rootDisplayEntriesForEdit(obj, effectiveParsedBillKind)
        : Object.entries(obj || {});
    return entries.map(([key, value]) => {
      const currentPath = [...path, key];
      const pathKey = currentPath.join(".");

      const displayValue =
        value === null &&
        shouldTreatNullAsEmptyDict(currentPath, effectiveParsedBillKind)
          ? {}
          : value;

      if (value === null && displayValue === null) {
        const billingDateMissing = isBillingPeriodDateKey(key);
        const numericLeaf =
          !billingDateMissing &&
          isParsedBillNumericScalarPath(currentPath, effectiveParsedBillKind);
        const mismatchEntry = getMismatchFieldEntryForPath(
          currentPath,
          mismatchFieldConfig,
        );
        const rootHl = billingDateMissing
          ? null
          : highlightForRootField(
              parsedBillValidation,
              key,
              effectiveParsedBillKind,
              mismatchEntry,
            );
        const nullRowClass = billingDateMissing
          ? BILLING_DATE_MISSING_ROW
          : rootHl.row;
        const nullInputClass = billingDateMissing
          ? `${BILLING_DATE_MISSING_INPUT} placeholder:text-red-400`
          : `${rootHl.input} placeholder:text-zinc-400`;
        const rootSectionKey =
          currentPath.length === 1
            ? validationSectionKeyForRootField(key, effectiveParsedBillKind)
            : null;
        const rootSectionConfidence = confidenceForValidationSection(
          parsedBillValidation,
          rootSectionKey,
        );
        return (
          <div key={pathKey} className={nullRowClass}>
            <KeyLabelRow
              path={currentPath}
              displayKey={key}
              canRename={canRename}
              onOpenRename={openRenameModal}
            >
              <div className="flex shrink-0 items-center gap-2">
                {rootSectionKey != null ? (
                  <ParsedFieldConfidenceBadge
                    confidence={rootSectionConfidence}
                  />
                ) : null}
                <RemoveXButton
                  path={currentPath}
                  ariaLabel="Remove field"
                  onRemove={requestDelete}
                />
              </div>
            </KeyLabelRow>
            {showFieldLevelMismatchExplainer(
              mismatchEntry,
              consolidateGasWaterFuelTotalMismatchMessage,
              currentPath,
              singleTotalValidationMismatchAnchorKey,
            ) ? (
              <p
                className={
                  (rootHl ?? PARSED_MISMATCH_HIGHLIGHT_RED).sectionBanner
                }
              >
                {mismatchMessageForSection(
                  mismatchEntry.sectionKey,
                  mismatchEntry.section,
                  effectiveParsedBillKind,
                )}
              </p>
            ) : null}
            <input
              type={numericLeaf ? "number" : "text"}
              step={numericLeaf ? "any" : undefined}
              aria-invalid={billingDateMissing}
              className={nullInputClass}
              value=""
              placeholder={
                billingDateMissing
                  ? "Billing date required (e.g. MM/DD/YYYY)"
                  : numericLeaf
                    ? "null — enter amount (leave empty to keep null)"
                    : "null — type a value (clear to keep null)"
              }
              onChange={(e) =>
                handleChange(
                  currentPath,
                  billingDateMissing
                    ? billingPeriodDateFromInput(e.target.value)
                    : numericLeaf
                      ? parsedBillNumberInputFromRaw(e.target.value)
                      : parseScalarFromInput(e.target.value),
                )
              }
            />
          </div>
        );
      }

      if (isChargeStyleLineItemMap(displayValue, key)) {
        if (level > 1) {
          return renderInlineObjectSection(currentPath, key, displayValue, pathKey, level);
        }
        const entries = Object.entries(displayValue);
        const sectionMismatch = getMismatchFieldEntryForPath(
          currentPath,
          mismatchFieldConfig,
        );
        const rootHl = highlightForRootField(
          parsedBillValidation,
          key,
          effectiveParsedBillKind,
          sectionMismatch,
        );
        const rootSectionKey =
          currentPath.length === 1
            ? validationSectionKeyForRootField(key, effectiveParsedBillKind)
            : null;
        const rootSectionConfidence = confidenceForValidationSection(
          parsedBillValidation,
          rootSectionKey,
        );
        const defaultOpenForSection = defaultOpenForParsedCollapsible(
          sectionMismatch,
          defaultSectionOpen,
        );
        const isOpen =
          openByPath[pathKey] ?? defaultOpenForSection;
        return (
          <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
            <CollapsibleSection
              title={parsedFieldKeyLabel(key)}
              titleTooltip={String(key)}
              titleBadge={
                <span className="flex flex-wrap items-center gap-2">
                  <FieldCountBadge>{entries.length} items</FieldCountBadge>
                  {rootSectionKey != null ? (
                    <ParsedFieldConfidenceBadge
                      confidence={rootSectionConfidence}
                    />
                  ) : null}
                </span>
              }
              open={isOpen}
              setOpen={(next) =>
                setPathOpen(pathKey, defaultOpenForSection, next)
              }
              rightActions={
                <ParsedCollapsibleToolbar
                  path={currentPath}
                  canRename={canRename}
                  onOpenRename={openRenameModal}
                  onRemove={requestDelete}
                />
              }
              bodyClassName="px-3 py-3 sm:px-4"
              className={
                rootHl === PARSED_MISMATCH_HIGHLIGHT_RED
                  ? rootHl.sectionShell
                  : "bg-foreground/25"
              }
            >
              {showFieldLevelMismatchExplainer(
                sectionMismatch,
                consolidateGasWaterFuelTotalMismatchMessage,
                currentPath,
                singleTotalValidationMismatchAnchorKey,
              ) ? (
                <p className={rootHl.sectionBanner}>
                  {mismatchMessageForSection(
                    sectionMismatch.sectionKey,
                    sectionMismatch.section,
                    effectiveParsedBillKind,
                  )}
                </p>
              ) : null}
              <AddFieldPseudoRow
                path={currentPath}
                compact
                onOpenAdd={openAddModal}
              />
              <ul className="min-w-0 space-y-3">
                {entries.map(([desc, amount]) => (
                  <li key={desc} className="min-w-0">
                    <KeyLabelRow
                      path={[...currentPath, desc]}
                      displayKey={desc}
                      raw
                      rowClassName="mb-1"
                      canRename={canRename}
                      onOpenRename={openRenameModal}
                    >
                      <RemoveXButton
                        path={[...currentPath, desc]}
                        ariaLabel={`Remove ${desc}`}
                        onRemove={requestDelete}
                      />
                    </KeyLabelRow>
                    <input
                      type="number"
                      className={`${PARSED_TEXT_INPUT} sm:max-w-xs`}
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
            </CollapsibleSection>
          </div>
        );
      }

      if (typeof displayValue === "object" && !Array.isArray(displayValue)) {
        if (level > 1) {
          return renderInlineObjectSection(currentPath, key, displayValue, pathKey, level);
        }
        const entriesCount = Object.keys(displayValue || {}).length;
        const sectionMismatch = getMismatchFieldEntryForPath(
          currentPath,
          mismatchFieldConfig,
        );
        const rootHl = highlightForRootField(
          parsedBillValidation,
          key,
          effectiveParsedBillKind,
          sectionMismatch,
        );
        const rootSectionKey =
          currentPath.length === 1
            ? validationSectionKeyForRootField(key, effectiveParsedBillKind)
            : null;
        const rootSectionConfidence = confidenceForValidationSection(
          parsedBillValidation,
          rootSectionKey,
        );
        const defaultOpenForSection = defaultOpenForParsedCollapsible(
          sectionMismatch,
          defaultSectionOpen,
        );
        const isOpen =
          openByPath[pathKey] ?? defaultOpenForSection;
        return (
          <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
            <CollapsibleSection
              title={parsedFieldKeyLabel(key)}
              titleTooltip={String(key)}
              titleBadge={
                <span className="flex flex-wrap items-center gap-2">
                  <FieldCountBadge>{entriesCount} fields</FieldCountBadge>
                  {rootSectionKey != null ? (
                    <ParsedFieldConfidenceBadge
                      confidence={rootSectionConfidence}
                    />
                  ) : null}
                </span>
              }
              open={isOpen}
              setOpen={(next) =>
                setPathOpen(pathKey, defaultOpenForSection, next)
              }
              rightActions={
                <ParsedCollapsibleToolbar
                  path={currentPath}
                  canRename={canRename}
                  onOpenRename={openRenameModal}
                  onRemove={requestDelete}
                />
              }
              bodyClassName="px-3 py-3 sm:px-4"
              className={
                rootHl === PARSED_MISMATCH_HIGHLIGHT_RED
                  ? rootHl.sectionShell
                  : "bg-foreground/25"
              }
            >
              {showFieldLevelMismatchExplainer(
                sectionMismatch,
                consolidateGasWaterFuelTotalMismatchMessage,
                currentPath,
                singleTotalValidationMismatchAnchorKey,
              ) ? (
                <p className={rootHl.sectionBanner}>
                  {mismatchMessageForSection(
                    sectionMismatch.sectionKey,
                    sectionMismatch.section,
                    effectiveParsedBillKind,
                  )}
                </p>
              ) : null}
              <AddFieldPseudoRow
                path={currentPath}
                compact
                onOpenAdd={openAddModal}
              />
              <div className="min-w-0 space-y-0">
                {renderObject(displayValue, currentPath, level + 1)}
              </div>
            </CollapsibleSection>
          </div>
        );
      }

      if (isBillingPeriodDateKey(key)) {
        const billingDateMissing = isBillingPeriodValueMissing(value);
        const display =
          value === null || value === undefined ? "" : String(value);
        return (
          <div
            key={pathKey}
            className={
              billingDateMissing ? BILLING_DATE_MISSING_ROW : PARSED_FIELD_ROW_OUTER
            }
          >
            <KeyLabelRow
              path={currentPath}
              displayKey={key}
              canRename={canRename}
              onOpenRename={openRenameModal}
            >
              <RemoveXButton
                path={currentPath}
                ariaLabel="Remove field"
                onRemove={requestDelete}
              />
            </KeyLabelRow>
            <input
              type="text"
              aria-invalid={billingDateMissing}
              className={
                billingDateMissing ? BILLING_DATE_MISSING_INPUT : PARSED_TEXT_INPUT
              }
              value={display}
              onChange={(e) =>
                handleChange(
                  currentPath,
                  billingPeriodDateFromInput(e.target.value),
                )
              }
            />
          </div>
        );
      }

      const isNumber = typeof displayValue === "number";
      const numericLeaf = isParsedBillNumericScalarPath(
        currentPath,
        effectiveParsedBillKind,
      );
      const useNumericInput = isNumber || numericLeaf;
      const scalarMismatchEntry = getMismatchFieldEntryForPath(
        currentPath,
        mismatchFieldConfig,
      );
      const rootHl = highlightForRootField(
        parsedBillValidation,
        key,
        effectiveParsedBillKind,
        scalarMismatchEntry,
      );
      const rootSectionKey =
        currentPath.length === 1
          ? validationSectionKeyForRootField(key, effectiveParsedBillKind)
          : null;
      const rootSectionConfidence = confidenceForValidationSection(
        parsedBillValidation,
        rootSectionKey,
      );
      const scalarRowClass = rootHl.row;
      const scalarInputClass = rootHl.input;
      return (
        <div key={pathKey} className={scalarRowClass}>
          <KeyLabelRow
            path={currentPath}
            displayKey={key}
            canRename={canRename}
            onOpenRename={openRenameModal}
          >
            <div className="flex shrink-0 items-center gap-2">
              {rootSectionKey != null ? (
                <ParsedFieldConfidenceBadge
                  confidence={rootSectionConfidence}
                />
              ) : null}
              <RemoveXButton
                path={currentPath}
                ariaLabel="Remove field"
                onRemove={requestDelete}
              />
            </div>
          </KeyLabelRow>
          {showFieldLevelMismatchExplainer(
            scalarMismatchEntry,
            consolidateGasWaterFuelTotalMismatchMessage,
            currentPath,
            singleTotalValidationMismatchAnchorKey,
          ) ? (
            <p className={rootHl.sectionBanner}>
              {mismatchMessageForSection(
                scalarMismatchEntry.sectionKey,
                scalarMismatchEntry.section,
                effectiveParsedBillKind,
              )}
            </p>
          ) : null}
          <input
            type={useNumericInput ? "number" : "text"}
            step={useNumericInput ? "any" : undefined}
            className={scalarInputClass}
            value={
              useNumericInput
                ? displayForNumericParsedField(displayValue)
                : (displayValue ?? "")
            }
            onChange={(e) =>
              handleChange(
                currentPath,
                useNumericInput
                  ? parsedBillNumberInputFromRaw(e.target.value)
                  : e.target.value,
              )
            }
          />
        </div>
      );
    });
  };

  return (
    <div className="min-w-0 w-full max-w-full text-base">
      {pdfindex == null || subPDFindex == null ? (
        <p className="text-text_color/60">No bill selected</p>
      ) : null}
      {parsedBillRoot ? (
        <div className="min-w-0 space-y-0">
          {parsedBillValidation &&
          Object.keys(parsedBillValidation.sections || {}).length > 0 ? (
            <div className={PARSED_CONFIDENCE_SUMMARY_STRIP}>
              <div className="flex min-w-0 flex-1 flex-col gap-1.5">
                <div className="flex items-center gap-2">
                  <span className="text-base font-extrabold tracking-tight text-text_color underline decoration-2 decoration-black underline-offset-4">
                    Parse confidence info:
                  </span>
                  <ParsedConfidenceInfoIconButton
                    onClick={() => setParsedConfidenceInfoOpen(true)}
                  />
                </div>
                <p className="text-xs leading-snug text-text_color/65">
                  <strong className="font-semibold text-text_color/80">
                    Confidence is shown per root-level key;
                  </strong>{" "}
                  <strong className="font-semibold text-text_color/80">
                    keys in the same validation group share the same score.
                  </strong>{" "}
                  Not every field is checked for confidence—only amounts that
                  feed the validation rules (see info).
                </p>
              </div>
            </div>
          ) : null}
          <AddFieldPseudoRow
            path={[]}
            compact={false}
            onOpenAdd={openAddModal}
          />
          {renderObject(parsedBillRoot)}
        </div>
      ) : (
        <p className="text-text_color/70">No bill data available</p>
      )}

      {addModalOpen ? (
        <div className={PARSED_MODAL_OVERLAY}>
          <div className={PARSED_MODAL_PANEL}>
            <h3 className="mb-1 text-lg font-semibold">Add field</h3>
            <p className="mb-4 text-sm text-black/70">
              Adds a new key/value{" "}
              {addModalPath.length
                ? `under \`${addModalPath.join(".")}\``
                : "at the root"}
              .
            </p>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="sm:col-span-1">
                <label className="mb-1 block text-sm font-semibold text-black/80">
                  Key
                </label>
                <input
                  className={ADD_MODAL_CONTROL}
                  placeholder="e.g. total"
                  value={addKey}
                  onChange={(e) => {
                    setAddKey(e.target.value);
                    setAddError("");
                  }}
                />
              </div>
              <div className="sm:col-span-1">
                <label className="mb-1 block text-sm font-semibold text-black/80">
                  Type
                </label>
                <select
                  className={`${ADD_MODAL_CONTROL} cursor-pointer`}
                  value={addMode}
                  onChange={(e) => {
                    setAddMode(e.target.value);
                    setAddError("");
                  }}
                >
                  <option value="string">string</option>
                  <option value="number">number</option>
                  <option value="boolean">boolean</option>
                  <option value="null">null</option>
                  <option value="json">json</option>
                </select>
              </div>
              <div className="sm:col-span-1">
                <label className="mb-1 block text-sm font-semibold text-black/80">
                  Value
                </label>
                <input
                  className={`${ADD_MODAL_CONTROL} disabled:cursor-not-allowed disabled:bg-zinc-100 disabled:text-zinc-500`}
                  placeholder={
                    addMode === "json"
                      ? '{"a":1}'
                      : addMode === "null"
                        ? "(ignored)"
                        : "value"
                  }
                  value={addValue}
                  onChange={(e) => {
                    setAddValue(e.target.value);
                    setAddError("");
                  }}
                  disabled={addMode === "null"}
                />
              </div>
            </div>

            {addError ? (
              <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
                {addError}
              </p>
            ) : null}

            <div className="mt-5 flex items-center justify-end gap-3">
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2 text-sm"
                onClick={() => setAddModalOpen(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-900 px-4 py-2 text-sm text-white hover:bg-zinc-950"
                onClick={() => {
                  const key = String(addKey || "").trim();
                  if (!key) {
                    setAddError("Key is required.");
                    return;
                  }
                  try {
                    const v = coerceValue(addValue, addMode);
                    handleChange([...addModalPath, key], v);
                    setAddModalOpen(false);
                  } catch {
                    setAddError("Invalid JSON value.");
                  }
                }}
              >
                Add
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {renameModalOpen ? (
        <div className={PARSED_MODAL_OVERLAY}>
          <div className={PARSED_MODAL_PANEL}>
            <h3 className="mb-1 text-lg font-semibold">Rename key</h3>
            <p className="mb-4 text-sm text-black/70">
              Change the JSON property name. The value is unchanged.
            </p>
            <label className="mb-1 block text-sm font-semibold text-black/80">
              Key
            </label>
            <input
              className="box-border w-full rounded border border-zinc-300 bg-white px-3 py-2 text-base"
              value={renameDraft}
              onChange={(e) => {
                setRenameDraft(e.target.value);
                setRenameError("");
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter") applyRename();
              }}
              autoFocus
            />
            {renameError ? (
              <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
                {renameError}
              </p>
            ) : null}
            <div className="mt-5 flex items-center justify-end gap-3">
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-200 px-4 py-2 text-sm"
                onClick={() => {
                  setRenameModalOpen(false);
                  setRenamePath(null);
                  setRenameError("");
                }}
              >
                Cancel
              </button>
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-900 px-4 py-2 text-sm text-white hover:bg-zinc-950"
                onClick={applyRename}
              >
                Save
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {parsedConfidenceInfoOpen ? (
        <div
          className={PARSED_MODAL_OVERLAY}
          role="dialog"
          aria-modal="true"
          aria-labelledby="parsed-confidence-info-title"
          onClick={() => setParsedConfidenceInfoOpen(false)}
        >
          <div
            className={`${PARSED_MODAL_PANEL} flex max-h-[min(75vh,40rem)] flex-col overflow-hidden`}
            onClick={(e) => e.stopPropagation()}
          >
            <h3
              id="parsed-confidence-info-title"
              className="mb-3 shrink-0 text-lg font-semibold text-black"
            >
              How parsed confidence is calculated
            </h3>
            <div className="min-h-0 flex-1 overflow-y-auto pr-1 text-sm leading-relaxed">
              <ParsedConfidenceInfoModalBody
                utilityKind={effectiveParsedBillKind}
              />
            </div>
            <div className="mt-6 flex shrink-0 justify-end">
              <button
                type="button"
                className="cursor-pointer rounded-md bg-zinc-900 px-4 py-2 text-sm text-white hover:bg-zinc-950"
                onClick={() => setParsedConfidenceInfoOpen(false)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <ConfirmActionModal
        open={deleteConfirmOpen}
        title="Delete field?"
        message="This will remove the selected key/value from the parsed JSON. You can re-add it, but this delete cannot be undone."
        confirmLabel="Delete"
        onCancel={() => {
          setDeleteConfirmOpen(false);
          setDeletePath(null);
        }}
        onConfirm={() => {
          if (!deletePath) return;
          handleChange(deletePath, undefined);
          setDeleteConfirmOpen(false);
          setDeletePath(null);
        }}
      />
    </div>
  );
}
