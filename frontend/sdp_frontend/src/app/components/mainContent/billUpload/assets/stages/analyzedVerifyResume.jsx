"use client";

import ParsedHumanVerify from "./parsedHumanVerify";
import HumanVerifyResumeLoading from "../verify/HumanVerifyResumeLoading";
import { useResumeHumanVerifyPayload } from "../hooks/useResumeHumanVerifyPayload";

export default function AnalyzedVerifyResume({ jobId, api, setPopUpView }) {
  const data = useResumeHumanVerifyPayload(
    api,
    jobId,
    "bills",
    "Failed to load job for analysis resume:",
  );

  if (data === null) {
    return <HumanVerifyResumeLoading />;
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
