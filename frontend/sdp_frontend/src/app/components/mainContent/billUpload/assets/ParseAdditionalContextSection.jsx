"use client";

import { useEffect, useMemo, useState } from "react";
import CollapsibleSection from "./CollapsibleSection";

const MAX_PARSE_CONTEXT_CHARS = 2000;

function safeStorageGet(key) {
  if (typeof window === "undefined") return "";
  try {
    return window.localStorage.getItem(key) ?? "";
  } catch {
    return "";
  }
}

/** `null` when the key is absent (distinct from stored empty string). */
function safeStorageGetRaw(key) {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeStorageSet(key, value) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // ignore (storage disabled/quota/etc.)
  }
}

function normalizeParseContextText(raw) {
  if (typeof raw !== "string") return "";
  return raw.slice(0, MAX_PARSE_CONTEXT_CHARS).trim();
}

/** Same key scheme as the textarea in this module — use when building POST /jobs/:id/parse bodies. */
function parseContextStorageKey(jobId, imageId) {
  if (!jobId || !imageId) return null;
  return `sdp:parse_context:${jobId}:${imageId}`;
}

/** Last `additional_context` sent with POST /jobs/:id/parse for this PDF (normalized). */
function lastSentParseContextStorageKey(jobId, imageId) {
  if (!jobId || !imageId) return null;
  return `sdp:parse_last_sent_context:${jobId}:${imageId}`;
}

/** Latest saved additional context for this PDF (may be empty). */
export function getStoredParseAdditionalContext(jobId, imageId) {
  const key = parseContextStorageKey(jobId, imageId);
  if (!key) return "";
  return safeStorageGet(key);
}

/**
 * If we have not recorded a “last sent” snapshot yet for this PDF, seed it from the
 * textarea so non-failed bills cannot be re-parsed until the user edits context.
 */
export function ensureParseAdditionalContextBaseline(jobId, imageId) {
  const key = lastSentParseContextStorageKey(jobId, imageId);
  if (!key) return;
  if (safeStorageGetRaw(key) !== null) return;
  const baseline = normalizeParseContextText(
    getStoredParseAdditionalContext(jobId, imageId),
  );
  safeStorageSet(key, baseline);
}

export function getLastSentParseAdditionalContext(jobId, imageId) {
  const key = lastSentParseContextStorageKey(jobId, imageId);
  if (!key) return null;
  if (safeStorageGetRaw(key) === null) return null;
  return normalizeParseContextText(safeStorageGet(key));
}

/** True when the textarea differs from the last context included in a successful parse request. */
export function parseAdditionalContextChangedSinceLastParse(jobId, imageId) {
  ensureParseAdditionalContextBaseline(jobId, imageId);
  const current = normalizeParseContextText(
    getStoredParseAdditionalContext(jobId, imageId),
  );
  const last = getLastSentParseAdditionalContext(jobId, imageId);
  return current !== (last ?? "");
}

/**
 * After a successful POST /jobs/:id/parse, persist the exact `additional_context`
 * (or empty) that was sent per image so we can gate redundant retries.
 */
export function recordParseRequestContextSnapshots(jobId, items) {
  if (!jobId || !Array.isArray(items)) return;
  for (const item of items) {
    const imageId = item?.image_id;
    if (!imageId) continue;
    const sent = normalizeParseContextText(item?.additional_context ?? "");
    const key = lastSentParseContextStorageKey(jobId, imageId);
    if (key) safeStorageSet(key, sent);
  }
}

/**
 * Adds `additional_context` to a parse request object when the user saved non-empty text for that image.
 * @param {string} jobId
 * @param {string} imageId
 * @param {{ image_id: string, bill_ids: string[] }} base
 */
export function withOptionalAdditionalContext(jobId, imageId, base) {
  const trimmed = normalizeParseContextText(
    getStoredParseAdditionalContext(jobId, imageId),
  );
  if (!trimmed) return base;
  return { ...base, additional_context: trimmed };
}

export default function ParseAdditionalContextSection({
  jobId,
  imageId,
  enabled,
  open,
  setOpen,
  onContextChange,
}) {
  const storageKey = useMemo(() => {
    if (!jobId || !imageId) return null;
    return `sdp:parse_context:${jobId}:${imageId}`;
  }, [jobId, imageId]);

  const [text, setText] = useState(() =>
    storageKey ? safeStorageGet(storageKey) : "",
  );

  useEffect(() => {
    if (!storageKey) return;
    safeStorageSet(storageKey, text.slice(0, MAX_PARSE_CONTEXT_CHARS));
  }, [storageKey, text]);

  return (
    <CollapsibleSection
      title="Additional context"
      open={open}
      setOpen={setOpen}
      disabled={!enabled}
      className={!enabled ? "pointer-events-none" : ""}
    >
      <div className="flex flex-col gap-2">
        <div className="flex items-start justify-between gap-3">
          <p className="text-sm text-text_color/70">
            Additional context to improve parsing for this PDF.
          </p>
          <p className="shrink-0 text-xs text-text_color/60">
            {Math.min(text.length, MAX_PARSE_CONTEXT_CHARS)}/
            {MAX_PARSE_CONTEXT_CHARS}
          </p>
        </div>
        <textarea
          value={text}
          maxLength={MAX_PARSE_CONTEXT_CHARS}
          onChange={(e) => {
            const next = e.target.value.slice(0, MAX_PARSE_CONTEXT_CHARS);
            setText(next);
            if (storageKey) safeStorageSet(storageKey, next);
            onContextChange?.();
          }}
          rows={5}
          placeholder="Add any extra context you want the parser to consider…"
          className="w-full resize-y rounded-lg border border-darker_foregrund bg-background/50 px-3 py-2 text-sm text-text_color outline-none focus:border-background"
        />
      </div>
    </CollapsibleSection>
  );
}
