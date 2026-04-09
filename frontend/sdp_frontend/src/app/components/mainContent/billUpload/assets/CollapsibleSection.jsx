"use client";

import { useId, useMemo } from "react";

/**
 * Expandable panel with optional title tooltip (raw key), trailing badge, and extra header actions.
 * Open body scrolls inside `max-h-[38dvh]` so parent layouts stay predictable.
 */

function ChevronIcon({ open }) {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 20 20"
      aria-hidden="true"
      className={`shrink-0 transition-transform ${open ? "rotate-90" : ""}`}
    >
      <path
        fill="currentColor"
        d="M7.35 4.95a1 1 0 0 0 0 1.41L10.99 10l-3.64 3.64a1 1 0 1 0 1.41 1.41l4.35-4.35a1 1 0 0 0 0-1.41L8.76 4.95a1 1 0 0 0-1.41 0Z"
      />
    </svg>
  );
}

export default function CollapsibleSection({
  title,
  titleTooltip = null,
  titleBadge = null,
  titleAddon = null,
  open,
  setOpen,
  disabled = false,
  rightActions = null,
  children,
  className = "",
  bodyClassName = "max-h-[38dvh] overflow-y-auto overflow-x-auto px-3 py-3 sm:px-4",
}) {
  const contentId = useId();
  const buttonId = useMemo(() => `collapsible-${contentId}`, [contentId]);

  return (
    <section
      className={[
        "rounded-xl border border-darker_foregrund bg-foreground",
        disabled ? "opacity-60" : "",
        className,
      ].join(" ")}
    >
      <div className="flex items-center justify-between gap-2 px-3 py-2.5 sm:px-4">
        <div className="flex min-w-0 flex-1 items-center gap-1">
          <button
            id={buttonId}
            type="button"
            disabled={disabled}
            aria-expanded={open}
            aria-controls={contentId}
            onClick={() => {
              if (disabled) return;
              setOpen((v) => !v);
            }}
            className={[
              "flex min-w-0 flex-1 items-center gap-2 rounded-lg px-2 py-1 text-left text-sm font-semibold text-text_color",
              disabled
                ? "cursor-not-allowed"
                : "cursor-pointer hover:bg-white/5",
            ].join(" ")}
          >
            <ChevronIcon open={open} />
            <div className="flex min-w-0 flex-1 items-center gap-2">
              <span
                className="min-w-0 truncate"
                title={titleTooltip || undefined}
              >
                {title}
              </span>
              {titleBadge ? (
                <span className="flex shrink-0 items-center">{titleBadge}</span>
              ) : null}
            </div>
          </button>
          {titleAddon ? (
            <div className="flex shrink-0 items-center">{titleAddon}</div>
          ) : null}
        </div>

        <div className="flex shrink-0 items-center gap-2">{rightActions}</div>
      </div>

      {open ? (
        <div id={contentId} className="border-t border-darker_foregrund/80">
          <div className={bodyClassName}>{children}</div>
        </div>
      ) : null}
    </section>
  );
}
