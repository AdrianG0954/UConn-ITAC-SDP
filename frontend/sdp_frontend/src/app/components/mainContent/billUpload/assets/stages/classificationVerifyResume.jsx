"use client";

import ClassificationHumanVerify from "./classificationHumanVerify";
import HumanVerifyResumeLoading from "../humanVerifyResumeLoading";
import { useResumeHumanVerifyPayload } from "../useResumeHumanVerifyPayload";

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
