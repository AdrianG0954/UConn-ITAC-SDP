"use client";

import { useEffect, useState } from "react";
import { fetchResumeHumanVerifyPayload } from "../utils/humanVerifyJobHelpers";

const RESUME_FETCH_ERROR = {
  bills: "Failed to load job for parse resume:",
  info: "Failed to load job for classification resume:",
};

/**
 * Loads `{ data, job_id }` for human-verify resume flows (classification vs parsed).
 * Returns `null` until the first successful fetch; logs on failure (same as prior inline effects).
 */
/**
 * @param {string} [errorLogLabel] Optional `console.error` prefix (e.g. analysis resume uses `"bills"` but a different log line).
 */
export function useResumeHumanVerifyPayload(api, jobId, billsKey, errorLogLabel) {
  const [data, setData] = useState(null);
  const logLabel =
    errorLogLabel ?? RESUME_FETCH_ERROR[billsKey] ?? "Resume fetch failed:";

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const payload = await fetchResumeHumanVerifyPayload(
          api,
          jobId,
          billsKey,
        );
        if (!cancelled) setData(payload);
      } catch (e) {
        console.error(logLabel, e);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [api, jobId, billsKey, logLabel]);

  return data;
}
