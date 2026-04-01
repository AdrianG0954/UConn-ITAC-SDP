"use client";

import { useEffect, useState } from "react";
import { LoadingCircle } from "@/svg_icons";
import ClassificationHumanVerify from "./classificationHumanVerify";
import { RESUME_LOADING_OVERLAY } from "../humanVerifyModalTokens";
import { fetchResumeHumanVerifyPayload } from "../humanVerifyJobHelpers";

export default function ClassificationVerifyResume({
  jobId,
  api,
  setPopUpView,
  setParsedResponse,
}) {
  const [data, setData] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const payload = await fetchResumeHumanVerifyPayload(
          api,
          jobId,
          "info",
        );
        if (!cancelled) setData(payload);
      } catch (e) {
        console.error("Failed to load job for classification resume:", e);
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
    <ClassificationHumanVerify
      api={api}
      data={data}
      setParsedResponse={setParsedResponse}
      setPopUpView={setPopUpView}
    />
  );
}
