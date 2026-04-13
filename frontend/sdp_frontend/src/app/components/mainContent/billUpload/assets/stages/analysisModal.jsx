"use client";

import { useState } from "react";
import { CloseIcon } from "@/svg_icons";
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import {
  LOAD_BLOCK,
  OVERLAY,
  PANEL,
} from "../humanVerifyModalTokens";
import {
  buildCostBreakdownRows,
  buildMergedMonthlyRows,
  buildSummaryRows,
} from "./analysisModalLogic.js";
import { AnalysisModalTabPanels } from "./analysisModalSections.jsx";

function TabButton({ active, children, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full px-4 py-2 text-sm font-semibold transition ${
        active
          ? "bg-background text-black shadow-sm"
          : "bg-transparent text-text_color/70 hover:bg-white/40 hover:text-text_color"
      }`}
    >
      {children}
    </button>
  );
}

export default function AnalysisModal({
  analysisData,
  analysisPending,
  analysisError,
  onClose,
}) {
  const [activeTab, setActiveTab] = useState("overview");
  const costRows = buildCostBreakdownRows(analysisData);
  const summaryRows = buildSummaryRows(analysisData);
  const monthlyRows = buildMergedMonthlyRows(analysisData);

  const hasElectricityMonthly = monthlyRows.some(
    (row) => row.kwh_usage > 0 || row.kw_demand > 0,
  );
  const hasGasMonthly = monthlyRows.some((row) => row.gas_mmbtu > 0);
  const hasFuelMonthly = monthlyRows.some((row) => row.fuel_mmbtu > 0);
  const hasWaterMonthly = monthlyRows.some(
    (row) => row.water_kgal > 0 || row.water_cost > 0,
  );

  const hasKwhColumns = monthlyRows.some((row) => row.kwh_usage > 0 || row.kwh_cost > 0);
  const hasKwColumns = monthlyRows.some((row) => row.kw_demand > 0 || row.kw_cost > 0);
  const hasGasColumns = monthlyRows.some((row) => row.gas_mmbtu > 0 || row.gas_cost > 0);
  const hasFuelColumns = monthlyRows.some((row) => row.fuel_mmbtu > 0 || row.fuel_cost > 0);
  const hasWaterColumns = monthlyRows.some(
    (row) => row.water_kgal > 0 || row.water_cost > 0,
  );
  const hasFeeColumn = monthlyRows.some((row) => row.fee_cost > 0);
  const hasAnyCharts =
    hasElectricityMonthly || hasGasMonthly || hasFuelMonthly || hasWaterMonthly;

  return (
    <HumanVerifyModalPortal>
      <div className={`${OVERLAY} human-verify-modal`}>
        <div className="relative flex h-[min(98dvh,100dvh-0.35rem)] w-full max-w-[min(100vw-0.5rem,108rem)] flex-col gap-2 overflow-hidden rounded-2xl">
          <section className={`${PANEL} flex min-h-0 flex-1 flex-col overflow-hidden`}>
            <div className="mb-2 flex items-start justify-between gap-4 border-b border-darker_foregrund pb-2">
              <div>
                <h2 className="text-2xl font-semibold text-text_color">Utility Analysis</h2>
                <p className="text-sm text-text_color/65">
                  Switch views to focus on the overview, charts, or the full monthly table.
                </p>
              </div>
              <button
                type="button"
                aria-label="Close analysis"
                onClick={onClose}
                className="shrink-0 rounded-full p-2 hover:bg-white/10"
              >
                <CloseIcon color="#000000" className="h-8 w-8 fill-black" />
              </button>
            </div>

            {analysisPending ? (
              <div className={LOAD_BLOCK}>Running analysis...</div>
            ) : analysisError ? (
              <div className="flex flex-1 items-center justify-center rounded-xl border border-red-300 bg-red-50 px-6 py-8 text-center text-sm text-red-700">
                {analysisError}
              </div>
            ) : summaryRows.length === 0 ? (
              <div className="flex flex-1 items-center justify-center rounded-xl border border-darker_foregrund/40 bg-background/55 px-6 py-8 text-center text-sm text-text_color/65">
                No analysis data is available for this job yet.
              </div>
            ) : (
              <div className="min-h-0 flex flex-1 flex-col gap-3 overflow-y-auto overflow-x-hidden pb-2">
                <div className="sticky top-0 z-10 shrink-0 rounded-2xl border border-darker_foregrund/60 bg-background/95 p-2 shadow-sm backdrop-blur-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <TabButton active={activeTab === "overview"} onClick={() => setActiveTab("overview")}>
                      Overview
                    </TabButton>
                    <TabButton active={activeTab === "charts"} onClick={() => setActiveTab("charts")}>
                      Charts
                    </TabButton>
                    <TabButton active={activeTab === "monthly"} onClick={() => setActiveTab("monthly")}>
                      Monthly Table
                    </TabButton>
                  </div>
                </div>

                <AnalysisModalTabPanels
                  activeTab={activeTab}
                  analysisData={analysisData}
                  costRows={costRows}
                  summaryRows={summaryRows}
                  monthlyRows={monthlyRows}
                  hasElectricityMonthly={hasElectricityMonthly}
                  hasGasMonthly={hasGasMonthly}
                  hasFuelMonthly={hasFuelMonthly}
                  hasWaterMonthly={hasWaterMonthly}
                  hasKwhColumns={hasKwhColumns}
                  hasKwColumns={hasKwColumns}
                  hasGasColumns={hasGasColumns}
                  hasFuelColumns={hasFuelColumns}
                  hasWaterColumns={hasWaterColumns}
                  hasFeeColumn={hasFeeColumn}
                  hasAnyCharts={hasAnyCharts}
                />
              </div>
            )}
          </section>
        </div>
      </div>
    </HumanVerifyModalPortal>
  );
}
