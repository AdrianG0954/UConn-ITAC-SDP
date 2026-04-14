"use client";

import ClassificationHumanVerify from "./classificationHumanVerify";
import HumanVerifyResumeLoading from "../verify/HumanVerifyResumeLoading";
import { useResumeHumanVerifyPayload } from "../hooks/useResumeHumanVerifyPayload";

export default function ClassificationVerifyResume({
  jobId,
  api,
  setPopUpView,
  setParsedResponse,
}) {
  const data = useResumeHumanVerifyPayload(api, jobId, "info");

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
