"use client";

import { useEffect, useState } from "react";
import ParsedHumanVerify from "./parsedHumanVerify";
import HumanVerifyResumeLoading from "../humanVerifyResumeLoading";
import { fetchResumeHumanVerifyPayload } from "../humanVerifyJobHelpers";

export default function ParsedVerifyResume({ jobId, api, setPopUpView }) {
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
        console.error("Failed to load job for parse resume:", e);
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
    <ParsedHumanVerify api={api} data={data} setPopUpView={setPopUpView} />
  );
}
