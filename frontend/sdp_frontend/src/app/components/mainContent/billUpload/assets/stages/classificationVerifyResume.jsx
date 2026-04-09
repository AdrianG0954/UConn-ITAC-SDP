"use client";

import { useEffect, useState } from "react";
import ClassificationHumanVerify from "./classificationHumanVerify";
import HumanVerifyResumeLoading from "../humanVerifyResumeLoading";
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
        const payload = await fetchResumeHumanVerifyPayload(api, jobId, "info");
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
    return <HumanVerifyResumeLoading />;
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
