"use client";

/**
 * Editable tree for `bill.parsed_bill`. Paths are key segments from the JSON root.
 * `updateField(..., undefined)` removes a key (nested only); `renameKey` renames the last
 * path segment for nested keys only — root keys keep fixed names but values / value type stay editable.
 */

import { useEffect, useMemo, useState } from "react";
import CollapsibleSection from "../CollapsibleSection";
import ConfirmActionModal from "../modals/ConfirmActionModal";

import {
  ADD_MODAL_CONTROL,
  BILLING_DATE_MISSING_INPUT,
  BILLING_DATE_MISSING_ROW,
  PARSED_FIELD_ROW_OUTER,
  PARSED_MISMATCH_HIGHLIGHT_RED,
  PARSED_MODAL_OVERLAY,
  PARSED_MODAL_PANEL,
  PARSED_TEXT_INPUT,
  billingPeriodDateFromInput,
  buildMismatchFieldConfig,
  coalesceParsedBillKind,
  defaultOpenForParsedCollapsible,
  displayForNumericParsedField,
  EDIT_FIELD_MODAL_CONTROL,
  emptyValueForEditMode,
  fieldAllowsParsedBillValueTypeChange,
  gasWaterFuelWaterSingleTotalMismatchActive,
  getMismatchFieldEntryForPath,
  getParentObject,
  getValueAtPath,
  highlightForRootField,
  inferEditModalValueMode,
  isBillingPeriodDateKey,
  isBillingPeriodValueMissing,
  isChargeStyleLineItemMap,
  isParsedBillNumericScalarPath,
  isParsedBillRootPath,
  mismatchMessageForSection,
  orderedParsedBillRootEntries,
  parsedBillNumberInputFromRaw,
  parsedBillTopValidationAlert,
  parsedFieldKeyLabel,
  showFieldLevelMismatchExplainer,
} from "./parsedEditForm/parsedEditFormLogic.js";
import {
  AddFieldPseudoRow,
  KeyLabelRow,
  ParsedConfidenceInfoIconButton,
  ParsedConfidenceInfoModalBody,
  RemoveXButton,
  RenameKeyButton,
} from "./parsedEditForm/ParsedEditFormParts.jsx";
import { billHasParseError } from "../utils/humanVerifyJobHelpers";

export default function ParsedEditForm({
  json_data,
  pdfindex,
  subPDFindex,
  updateField,
  renameKey,
  disabled = false,
}) {
  const [openByPath, setOpenByPath] = useState({});
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [addModalPath, setAddModalPath] = useState([]);
  const [addKey, setAddKey] = useState("");
  const [addMode, setAddMode] = useState("text");
  const [addValue, setAddValue] = useState("");
  const [addError, setAddError] = useState("");
  const [parsedBillInfoOpen, setParsedBillInfoOpen] = useState(false);

  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [deletePath, setDeletePath] = useState(null);

  const [renameModalOpen, setRenameModalOpen] = useState(false);
  const [renamePath, setRenamePath] = useState(null);
  const [renameDraft, setRenameDraft] = useState("");
  const [renameError, setRenameError] = useState("");
  const [renameValueMode, setRenameValueMode] = useState("text");

  const defaultSectionOpen = false;

  useEffect(() => {
    if (!parsedBillInfoOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") setParsedBillInfoOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [parsedBillInfoOpen]);

  const setPathOpen = (pathKey, defaultOpen, updater) => {
    setOpenByPath((prev) => {
      const current = prev[pathKey] ?? defaultOpen;
      const next = typeof updater === "function" ? updater(current) : updater;
      if (current === next) return prev;
      return { ...prev, [pathKey]: next };
    });
  };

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

  const parseFailed = useMemo(() => billHasParseError(bill), [bill]);

  /** Hide validation/confidence UI when parse failed; still show raw `parsed_bill` for fixes. */
  const parsedBillValidationForUi = useMemo(
    () => (parseFailed ? null : parsedBillValidation),
    [parseFailed, parsedBillValidation],
  );

  const effectiveParsedBillKind = useMemo(
    () =>
      coalesceParsedBillKind(
        parsedBillValidationForUi?.kind,
        bill?.bill_type?.name,
      ),
    [parsedBillValidationForUi?.kind, bill?.bill_type?.name],
  );

  const mismatchFieldConfig = useMemo(
    () =>
      buildMismatchFieldConfig(parsedBillValidationForUi, bill?.bill_type?.name),
    [parsedBillValidationForUi, bill?.bill_type?.name],
  );

  const consolidateSingleTotalMismatchMessage = useMemo(
    () =>
      gasWaterFuelWaterSingleTotalMismatchActive(
        parsedBillValidationForUi,
        bill?.bill_type?.name,
      ),
    [parsedBillValidationForUi, bill?.bill_type?.name],
  );

  const topValidationAlert = useMemo(
    () =>
      parsedBillTopValidationAlert(
        parsedBillValidationForUi,
        bill?.bill_type?.name,
      ),
    [parsedBillValidationForUi, bill?.bill_type?.name],
  );
  const hasParseConfidenceSections = useMemo(
    () =>
      Boolean(
        parsedBillValidationForUi &&
          Object.keys(parsedBillValidationForUi.sections || {}).length > 0,
      ),
    [parsedBillValidationForUi],
  );

  useEffect(() => {
    if (parseFailed) setParsedBillInfoOpen(false);
  }, [parseFailed]);

  useEffect(() => {
    if (!hasParseConfidenceSections) {
      setParsedBillInfoOpen(false);
    }
  }, [hasParseConfidenceSections]);

  /** Electricity / gas / water / fuel: total mismatch is shown in the top banner only. */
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
      case "json": {
        const t = String(raw ?? "").trim();
        if (t === "") return null;
        return JSON.parse(t);
      }
      case "text":
      default:
        return raw ?? "";
    }
  };

  const openAddModal = (path) => {
    setAddModalPath(path);
    setAddKey("");
    setAddMode("text");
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
    const v = getValueAtPath(parsedBillRoot, path);
    setRenameValueMode(inferEditModalValueMode(v));
    setRenameModalOpen(true);
  };

  const showFieldEditPencil = Boolean(renameKey);

  const applyRename = () => {
    if (!renameKey || !renamePath?.length) return;
    if (isParsedBillRootPath(renamePath)) return;
    const trimmed = String(renameDraft ?? "").trim();
    if (!trimmed) {
      setRenameError("Name is required.");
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

  const renameRootNameLocked = Boolean(
    renameModalOpen && renamePath && isParsedBillRootPath(renamePath),
  );

  /** Collapsible root sections: charge maps and nested objects share the same chrome. */
  const renderCollapsibleParsedSection = (
    pathKey,
    currentPath,
    key,
    children,
  ) => {
    const sectionMismatch = getMismatchFieldEntryForPath(
      currentPath,
      mismatchFieldConfig,
    );
    const rootHl = highlightForRootField(
      parsedBillValidationForUi,
      key,
      effectiveParsedBillKind,
      sectionMismatch,
    );
    const defaultOpenForSection = defaultOpenForParsedCollapsible(
      sectionMismatch,
      defaultSectionOpen,
    );
    const isOpen = openByPath[pathKey] ?? defaultOpenForSection;
    return (
      <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
        <CollapsibleSection
          title={parsedFieldKeyLabel(key)}
          titleTooltip={String(key)}
          titleAddon={
            showFieldEditPencil ? (
              <RenameKeyButton
                path={currentPath}
                size="sm"
                showEditPencil
                onOpenRename={openRenameModal}
              />
            ) : null
          }
          open={isOpen}
          setOpen={(next) =>
            setPathOpen(pathKey, defaultOpenForSection, next)
          }
          rightActions={
            showFieldEditPencil && !isParsedBillRootPath(currentPath) ? (
              <RemoveXButton
                path={currentPath}
                ariaLabel="Remove section"
                size="sm"
                onRemove={requestDelete}
              />
            ) : null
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
            consolidateSingleTotalMismatchMessage,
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
          {children}
        </CollapsibleSection>
      </div>
    );
  };

  const renderInlineObjectSection = (currentPath, key, value, pathKey, level) => {
    const entries = Object.entries(value || {});
    const allowRowStructureEdit =
      showFieldEditPencil && !isParsedBillRootPath(currentPath);
    return (
      <div key={pathKey} className={PARSED_FIELD_ROW_OUTER}>
        <KeyLabelRow
          path={currentPath}
          displayKey={key}
          showEditPencil={showFieldEditPencil}
          onOpenRename={openRenameModal}
        >
          {allowRowStructureEdit ? (
            <RemoveXButton
              path={currentPath}
              ariaLabel="Remove section"
              onRemove={requestDelete}
            />
          ) : null}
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
          ) : null}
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
      const displayValue = value;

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
              parsedBillValidationForUi,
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
        const allowRowStructureEdit =
          showFieldEditPencil && !isParsedBillRootPath(currentPath);
        return (
          <div key={pathKey} className={nullRowClass}>
            <KeyLabelRow
              path={currentPath}
              displayKey={key}
              showEditPencil={showFieldEditPencil}
              onOpenRename={openRenameModal}
            >
              <div className="flex shrink-0 items-center gap-2">
                {allowRowStructureEdit ? (
                  <RemoveXButton
                    path={currentPath}
                    ariaLabel="Remove field"
                    onRemove={requestDelete}
                  />
                ) : null}
              </div>
            </KeyLabelRow>
            {showFieldLevelMismatchExplainer(
              mismatchEntry,
              consolidateSingleTotalMismatchMessage,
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
                    ? "0"
                    : "None"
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
        return renderCollapsibleParsedSection(pathKey, currentPath, key, (
          <ul className="min-w-0 space-y-3">
            {entries.map(([desc, amount]) => (
              <li key={desc} className="min-w-0">
                <KeyLabelRow
                  path={[...currentPath, desc]}
                  displayKey={desc}
                  raw
                  rowClassName="mb-1"
                  showEditPencil={showFieldEditPencil}
                  onOpenRename={openRenameModal}
                >
                  {showFieldEditPencil &&
                  !isParsedBillRootPath([...currentPath, desc]) ? (
                    <RemoveXButton
                      path={[...currentPath, desc]}
                      ariaLabel={`Remove ${desc}`}
                      onRemove={requestDelete}
                    />
                  ) : null}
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
        ));
      }

      if (typeof displayValue === "object" && !Array.isArray(displayValue)) {
        if (level > 1) {
          return renderInlineObjectSection(currentPath, key, displayValue, pathKey, level);
        }
        return renderCollapsibleParsedSection(pathKey, currentPath, key, (
          <div className="min-w-0 space-y-0">
            {renderObject(displayValue, currentPath, level + 1)}
          </div>
        ));
      }

      if (isBillingPeriodDateKey(key)) {
        const billingDateMissing = isBillingPeriodValueMissing(value);
        const display =
          value === null || value === undefined ? "" : String(value);
        const allowRowStructureEdit =
          showFieldEditPencil && !isParsedBillRootPath(currentPath);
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
              showEditPencil={showFieldEditPencil}
              onOpenRename={openRenameModal}
            >
              {allowRowStructureEdit ? (
                <RemoveXButton
                  path={currentPath}
                  ariaLabel="Remove field"
                  onRemove={requestDelete}
                />
              ) : null}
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
        parsedBillValidationForUi,
        key,
        effectiveParsedBillKind,
        scalarMismatchEntry,
      );
      const scalarRowClass = rootHl.row;
      const scalarInputClass = rootHl.input;
      const allowRowStructureEdit =
        showFieldEditPencil && !isParsedBillRootPath(currentPath);
      return (
        <div key={pathKey} className={scalarRowClass}>
          <KeyLabelRow
            path={currentPath}
            displayKey={key}
            showEditPencil={showFieldEditPencil}
            onOpenRename={openRenameModal}
          >
            <div className="flex shrink-0 items-center gap-2">
              {allowRowStructureEdit ? (
                <RemoveXButton
                  path={currentPath}
                  ariaLabel="Remove field"
                  onRemove={requestDelete}
                />
              ) : null}
            </div>
          </KeyLabelRow>
          {showFieldLevelMismatchExplainer(
            scalarMismatchEntry,
            consolidateSingleTotalMismatchMessage,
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
    <div className="relative min-w-0 w-full max-w-full text-base" aria-busy={disabled}>
      {disabled ? (
        <div className="absolute inset-0 z-50 flex items-start justify-center rounded-lg bg-white/50 pt-6 backdrop-blur-[1px]">
          <div className="rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm font-semibold text-zinc-900 shadow-sm">
            Retrying parse… editing is temporarily disabled
          </div>
        </div>
      ) : null}
      <div className={disabled ? "pointer-events-none select-none opacity-70" : undefined}>
      {pdfindex == null || subPDFindex == null ? (
        <p className="text-text_color/60">No bill selected</p>
      ) : null}
      {parsedBillRoot ? (
        <div className="min-w-0 space-y-0">
          {hasParseConfidenceSections ? (
            <div className="mb-2">
              <div className="mb-1.5 flex flex-wrap items-center gap-1.5 px-0 py-0 text-xs text-text_color/85">
                <div className="flex min-w-0 flex-1 items-center gap-2">
                  <span className="text-xs font-semibold tracking-tight text-text_color">
                    Parse Confidence Info
                  </span>
                  <ParsedConfidenceInfoIconButton
                    onClick={() => setParsedBillInfoOpen(true)}
                  />
                </div>
              </div>
              {topValidationAlert ? (
                <div
                  className={`mb-3 ${PARSED_MISMATCH_HIGHLIGHT_RED.sectionBanner}`}
                  role="alert"
                >
                  {topValidationAlert}
                </div>
              ) : null}
            </div>
          ) : null}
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
                  Name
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
                  <option value="text">text</option>
                  <option value="number">number</option>
                  <option value="json">json</option>
                </select>
              </div>
              <div
                className={
                  addMode === "json" ? "sm:col-span-3" : "sm:col-span-1"
                }
              >
                <label className="mb-1 block text-sm font-semibold text-black/80">
                  Value
                </label>
                {addMode === "json" ? (
                  <textarea
                    className={`${ADD_MODAL_CONTROL} min-h-[6.5rem] resize-y text-sm leading-snug`}
                    placeholder='e.g. {"a": 1}'
                    value={addValue}
                    rows={5}
                    spellCheck={false}
                    onChange={(e) => {
                      setAddValue(e.target.value);
                      setAddError("");
                    }}
                  />
                ) : (
                  <input
                    className={ADD_MODAL_CONTROL}
                    placeholder={
                      addMode === "number"
                        ? "e.g. 123.45"
                        : "e.g. 12/31/2026"
                    }
                    value={addValue}
                    onChange={(e) => {
                      setAddValue(e.target.value);
                      setAddError("");
                    }}
                  />
                )}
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
                  const key = String(addKey || "")
                    .trim()
                    .toLowerCase()
                    .replace(/\s+/g, "_");
                  if (!key) {
                    setAddError("Name is required.");
                    return;
                  }
                  let v;
                  try {
                    v = coerceValue(addValue, addMode);
                  } catch {
                    setAddError("Invalid JSON.");
                    return;
                  }
                  if (
                    addMode === "number" &&
                    v === null &&
                    String(addValue ?? "").trim() !== ""
                  ) {
                    setAddError("Enter a valid number.");
                    return;
                  }
                  handleChange([...addModalPath, key], v);
                  setAddModalOpen(false);
                }}
              >
                Add
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {parsedBillInfoOpen ? (
        <div
          className={PARSED_MODAL_OVERLAY}
          role="dialog"
          aria-modal="true"
          aria-labelledby="parsed-bill-info-title"
          onClick={() => setParsedBillInfoOpen(false)}
        >
          <div
            className={`${PARSED_MODAL_PANEL} flex max-h-[min(75vh,40rem)] flex-col overflow-hidden`}
            onClick={(e) => e.stopPropagation()}
          >
            <h3
              id="parsed-bill-info-title"
              className="mb-3 shrink-0 text-lg font-semibold text-black"
            >
              Parse bill validation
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
                onClick={() => setParsedBillInfoOpen(false)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {renameModalOpen ? (
        <div className={PARSED_MODAL_OVERLAY}>
          <div className={PARSED_MODAL_PANEL}>
            <h3 className="mb-1 text-lg font-semibold">Edit field</h3>
            <p className="mb-4 text-sm text-black/70">
              {renameRootNameLocked
                ? "Top-level field names are fixed. You can still change the value type below (only allowed for empty objects)."
                : "Update the field name. Changing value type resets the value to an empty string for text, 0 for number, or an empty object for json (only allowed for empty objects)."}
            </p>
            <label className="mb-1 block text-sm font-semibold text-black/80">
              Name
            </label>
            <input
              className={`${EDIT_FIELD_MODAL_CONTROL} ${
                renameRootNameLocked ? "cursor-not-allowed bg-zinc-100 text-black/70" : ""
              }`}
              readOnly={renameRootNameLocked}
              aria-readonly={renameRootNameLocked || undefined}
              value={renameDraft}
              onChange={(e) => {
                setRenameDraft(e.target.value);
                setRenameError("");
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !renameRootNameLocked) applyRename();
              }}
              autoFocus
            />
            {renameError ? (
              <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
                {renameError}
              </p>
            ) : null}
            {renamePath &&
            parsedBillRoot &&
            fieldAllowsParsedBillValueTypeChange(
              renamePath,
              getValueAtPath(parsedBillRoot, renamePath),
            ) ? (
              <>
                <label className="mb-1 mt-4 block text-sm font-semibold text-black/80">
                  Value type
                </label>
                <select
                  disabled={disabled}
                  aria-label="Value type"
                  className={`${EDIT_FIELD_MODAL_CONTROL} cursor-pointer text-black`}
                  value={renameValueMode}
                  onChange={(e) => {
                    const nextMode = e.target.value;
                    if (nextMode === renameValueMode) return;
                    setRenameValueMode(nextMode);
                    if (renamePath?.length) {
                      handleChange(
                        renamePath,
                        emptyValueForEditMode(nextMode),
                      );
                    }
                  }}
                >
                  <option value="text">text</option>
                  <option value="number">number</option>
                  <option value="json">json</option>
                </select>
              </>
            ) : null}
            <div className="mt-5 flex items-center justify-end gap-3">
              {renameRootNameLocked ? (
                <button
                  type="button"
                  className="cursor-pointer rounded-md bg-zinc-900 px-4 py-2 text-sm text-white hover:bg-zinc-950"
                  onClick={() => {
                    setRenameModalOpen(false);
                    setRenamePath(null);
                    setRenameError("");
                  }}
                >
                  Close
                </button>
              ) : (
                <>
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
                </>
              )}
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
    </div>
  );
}
