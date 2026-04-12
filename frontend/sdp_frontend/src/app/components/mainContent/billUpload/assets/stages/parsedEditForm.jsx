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

/** Key / Type / Value row in the add-field modal: same visual height for input vs native select. */
const ADD_MODAL_CONTROL =
  "box-border h-10 min-h-[2.5rem] w-full rounded border border-zinc-300 bg-white px-3 text-base leading-normal text-black";

const PARSED_TEXT_INPUT =
  "box-border w-full min-w-0 max-w-full rounded border border-zinc-400 bg-white px-3 py-2 text-base text-black";

/** Flat maps whose keys look like utility line descriptors (not generic nested objects). */
function isChargeStyleLineItemMap(value) {
  return (
    typeof value === "object" &&
    value != null &&
    !Array.isArray(value) &&
    Object.keys(value).some(
      (k) => k.includes("kWh") || k.includes("KW") || k.includes("$"),
    )
  );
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
  const tail = keys.filter((k) => !BILLING_PERIOD_KEYS_FIRST.includes(k));
  return [...head, ...tail].map((k) => [k, obj[k]]);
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

  const bill = useMemo(() => {
    if (pdfindex == null || subPDFindex == null) return null;
    const pdfID = Object.keys(json_data.data)[pdfindex];
    const billID = Object.keys(json_data.data[pdfID].bills)[subPDFindex];
    return json_data.data[pdfID].bills[billID] ?? null;
  }, [json_data, pdfindex, subPDFindex]);

  const parsedBillRoot = useMemo(() => bill?.parsed_bill ?? null, [bill]);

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
        ? orderedParsedBillRootEntries(obj)
        : Object.entries(obj || {});
    return entries.map(([key, value]) => {
      const currentPath = [...path, key];
      const pathKey = currentPath.join(".");

      if (value === null) {
        const billingDateMissing = isBillingPeriodDateKey(key);
        return (
          <div
            key={pathKey}
            className={billingDateMissing ? BILLING_DATE_MISSING_ROW : PARSED_FIELD_ROW_OUTER}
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
                billingDateMissing
                  ? `${BILLING_DATE_MISSING_INPUT} placeholder:text-red-400`
                  : `${PARSED_TEXT_INPUT} placeholder:text-zinc-400`
              }
              value=""
              placeholder="null — type a value (clear to keep null)"
              onChange={(e) =>
                handleChange(
                  currentPath,
                  isBillingPeriodDateKey(key)
                    ? billingPeriodDateFromInput(e.target.value)
                    : parseScalarFromInput(e.target.value),
                )
              }
            />
          </div>
        );
      }

      if (isChargeStyleLineItemMap(value)) {
        if (level > 1) {
          return renderInlineObjectSection(currentPath, key, value, pathKey, level);
        }
        const entries = Object.entries(value);
        const isOpen = openByPath[pathKey] ?? defaultSectionOpen;
        return (
          <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
            <CollapsibleSection
              title={parsedFieldKeyLabel(key)}
              titleTooltip={String(key)}
              titleBadge={
                <FieldCountBadge>{entries.length} items</FieldCountBadge>
              }
              open={isOpen}
              setOpen={(next) => setPathOpen(pathKey, defaultSectionOpen, next)}
              rightActions={
                <ParsedCollapsibleToolbar
                  path={currentPath}
                  canRename={canRename}
                  onOpenRename={openRenameModal}
                  onRemove={requestDelete}
                />
              }
              bodyClassName="px-3 py-3 sm:px-4"
              className="bg-foreground/25"
            >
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

      if (typeof value === "object" && !Array.isArray(value)) {
        if (level > 1) {
          return renderInlineObjectSection(currentPath, key, value, pathKey, level);
        }
        const entriesCount = Object.keys(value || {}).length;
        const isOpen = openByPath[pathKey] ?? defaultSectionOpen;
        return (
          <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
            <CollapsibleSection
              title={parsedFieldKeyLabel(key)}
              titleTooltip={String(key)}
              titleBadge={
                <FieldCountBadge>{entriesCount} fields</FieldCountBadge>
              }
              open={isOpen}
              setOpen={(next) => setPathOpen(pathKey, defaultSectionOpen, next)}
              rightActions={
                <ParsedCollapsibleToolbar
                  path={currentPath}
                  canRename={canRename}
                  onOpenRename={openRenameModal}
                  onRemove={requestDelete}
                />
              }
              bodyClassName="px-3 py-3 sm:px-4"
              className="bg-foreground/25"
            >
              <AddFieldPseudoRow
                path={currentPath}
                compact
                onOpenAdd={openAddModal}
              />
              <div className="min-w-0 space-y-0">
                {renderObject(value, currentPath, level + 1)}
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

      const isNumber = typeof value === "number";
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
              ariaLabel="Remove field"
              onRemove={requestDelete}
            />
          </KeyLabelRow>
          <input
            type={isNumber ? "number" : "text"}
            className={PARSED_TEXT_INPUT}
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
      {pdfindex == null || subPDFindex == null ? (
        <p className="text-text_color/60">No bill selected</p>
      ) : null}
      {parsedBillRoot ? (
        <div className="min-w-0 space-y-0">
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
