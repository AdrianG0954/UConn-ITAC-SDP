"use client";

import ParsedHumanVerify from "./parsedHumanVerify";
import HumanVerifyResumeLoading from "../humanVerifyResumeLoading";
import { useResumeHumanVerifyPayload } from "../useResumeHumanVerifyPayload";

export default function ParsedVerifyResume({ jobId, api, setPopUpView }) {
  const data = useResumeHumanVerifyPayload(api, jobId, "bills");

  if (data === null) {
    return <HumanVerifyResumeLoading />;
  }

  return (
    <ParsedHumanVerify api={api} data={data} setPopUpView={setPopUpView} />
  );
}
