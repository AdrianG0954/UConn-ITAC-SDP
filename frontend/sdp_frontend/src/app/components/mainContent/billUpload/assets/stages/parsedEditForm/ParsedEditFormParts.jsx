"use client";

import {
  asSectionConfidence,
  confidencePercentLabel,
  parsedFieldKeyLabel,
  parsedValidationBadgeClass,
} from "./parsedEditFormLogic.js";

export function PencilIcon({ className }) {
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

export function ParsedFieldConfidenceBadge({ confidence }) {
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

export function ParsedConfidenceInfoIconButton({ onClick }) {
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
export function ParsedConfidenceInfoModalBody({ utilityKind }) {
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
        for the total check. NOTE:{" "}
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

export function RemoveXButton({ path, ariaLabel = "Remove", size = "md", onRemove }) {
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

export function AddFieldPseudoRow({ path, compact, onOpenAdd }) {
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

export function RenameKeyButton({ path, size = "md", showEditPencil, onOpenRename }) {
  if (!showEditPencil) return null;
  const sm =
    "inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-white/10 text-text_color/90 hover:bg-white/20";
  const md =
    "inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-white/10 text-text_color/90 hover:bg-white/20";
  return (
    <button
      type="button"
      aria-label="Edit field"
      title="Edit field"
      className={size === "sm" ? sm : md}
      onClick={() => onOpenRename(path)}
    >
      <PencilIcon className="opacity-90" />
    </button>
  );
}

export function KeyLabelRow({
  path,
  displayKey,
  raw = false,
  rowClassName = "mb-1.5",
  children,
  showEditPencil,
  onOpenRename,
}) {
  return (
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
          showEditPencil={showEditPencil}
          onOpenRename={onOpenRename}
        />
      </div>
      {children}
    </div>
  );
}
