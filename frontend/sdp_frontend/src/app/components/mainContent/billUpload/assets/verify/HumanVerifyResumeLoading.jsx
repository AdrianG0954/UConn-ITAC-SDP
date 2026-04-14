"use client";

import { LoadingCircle } from "@/svg_icons";
import { RESUME_LOADING_OVERLAY } from "../utils/humanVerifyModalTokens";

/** Shared full-screen spinner while `fetchResumeHumanVerifyPayload` runs for resume flows. */
export default function HumanVerifyResumeLoading() {
  return (
    <div className={RESUME_LOADING_OVERLAY}>
      <LoadingCircle className="aspect-square w-32 stroke-background" />
    </div>
  );
}
