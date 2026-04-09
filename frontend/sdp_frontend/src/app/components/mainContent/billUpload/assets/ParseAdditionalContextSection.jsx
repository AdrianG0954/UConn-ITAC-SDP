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

function safeStorageSet(key, value) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // ignore (storage disabled/quota/etc.)
  }
}

/** Same key scheme as the textarea in this module — use when building POST /jobs/:id/parse bodies. */
function parseContextStorageKey(jobId, imageId) {
  if (!jobId || !imageId) return null;
  return `sdp:parse_context:${jobId}:${imageId}`;
}

/** Latest saved additional context for this PDF (may be empty). */
function getStoredParseAdditionalContext(jobId, imageId) {
  const key = parseContextStorageKey(jobId, imageId);
  if (!key) return "";
  return safeStorageGet(key);
}

/**
 * Adds `additional_context` to a parse request object when the user saved non-empty text for that image.
 * @param {string} jobId
 * @param {string} imageId
 * @param {{ image_id: string, bill_ids: string[] }} base
 */
export function withOptionalAdditionalContext(jobId, imageId, base) {
  const raw = getStoredParseAdditionalContext(jobId, imageId);
  const trimmed =
    typeof raw === "string" ? raw.slice(0, MAX_PARSE_CONTEXT_CHARS).trim() : "";
  if (!trimmed) return base;
  return { ...base, additional_context: trimmed };
}

export default function ParseAdditionalContextSection({
  jobId,
  imageId,
  enabled,
  open,
  setOpen,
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
          onChange={(e) =>
            setText(e.target.value.slice(0, MAX_PARSE_CONTEXT_CHARS))
          }
          rows={5}
          placeholder="Add any extra context you want the parser to consider…"
          className="w-full resize-y rounded-lg border border-darker_foregrund bg-background/50 px-3 py-2 text-sm text-text_color outline-none focus:border-background"
        />
      </div>
    </CollapsibleSection>
  );
}
