"use client";

import { useEffect, useState } from "react";
import { LoadingCircle } from "@/svg_icons";
import ParsedHumanVerify from "./parsedHumanVerify";
import { RESUME_LOADING_OVERLAY } from "../humanVerifyModalTokens";
import { fetchResumeHumanVerifyPayload } from "../humanVerifyJobHelpers";

export default function AnalyzedVerifyResume({ jobId, api, setPopUpView }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const payload = await fetchResumeHumanVerifyPayload(
          api,
          jobId,
          "bills",
        );
        if (!cancelled) setData(payload);
      } catch (e) {
        console.error("Failed to load job for analysis resume:", e);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [api, jobId]);

  if (data === null) {
    return (
      <div className={RESUME_LOADING_OVERLAY}>
        <LoadingCircle className="aspect-square w-32 stroke-background" />
      </div>
    );
  }

  return (
    <ParsedHumanVerify
      api={api}
      data={data}
      setPopUpView={setPopUpView}
      openAnalysisOnLoad
      analysisFromStoredOnly
    />
  );
}
