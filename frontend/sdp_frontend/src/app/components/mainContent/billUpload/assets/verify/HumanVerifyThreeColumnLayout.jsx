"use client";

import {
  LEFT_COLUMN,
  OVERLAY,
  PANEL,
  PDF_COLUMN,
  RIGHT_COLUMN,
  SHELL,
} from "../utils/humanVerifyModalTokens";

/**
 * Shared three-column shell for human-verify modals (classification + parse).
 * Renders the overlay, SHELL grid, and column wrappers; callers supply column bodies.
 * Optional `belowShell` renders inside the overlay after the grid (e.g. stacked modals).
 */
export default function HumanVerifyThreeColumnLayout({
  sidebar,
  pdf,
  rightPanel,
  belowShell = null,
}) {
  return (
    <div className={OVERLAY}>
      <div className={SHELL}>
        <aside className={LEFT_COLUMN}>
          <section
            className={`${PANEL} flex min-h-0 flex-1 flex-col overflow-hidden`}
          >
            {sidebar}
          </section>
        </aside>
        <section className={`${PDF_COLUMN} ${PANEL}`}>{pdf}</section>
        <aside className={RIGHT_COLUMN}>
          <section
            className={`flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden ${PANEL}`}
          >
            {rightPanel}
          </section>
        </aside>
      </div>
      {belowShell}
    </div>
  );
}
