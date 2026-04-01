"use client";

import { createPortal } from "react-dom";
import { useEffect, useState } from "react";

/** Mounts human-verify UI on document.body for true fullscreen (classification + parsing). */
export default function HumanVerifyModalPortal({ children }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  if (!mounted) return null;
  return createPortal(children, document.body);
}
