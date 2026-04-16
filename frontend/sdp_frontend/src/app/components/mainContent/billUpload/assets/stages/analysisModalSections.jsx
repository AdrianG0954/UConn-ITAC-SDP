"use client";

import AnalysisPlot from "../analysisPlot";
import { PANEL } from "../utils/humanVerifyModalTokens";
import {
  CHART_FONT_FAMILY,
  CHART_FONT_SIZE,
  NAVY,
  PIE_COLORS,
  WHITE,
  buildLineChartData,
  buildMonthlyCsvRows,
  buildSummaryCsvRows,
  downloadCsv,
  formatCurrency,
  formatNumber,
} from "./analysisModalLogic.js";

function SectionHeader({ title, onExport, exportLabel = "Export CSV" }) {
  return (
    <div className="mb-2 flex items-center justify-between gap-3">
      <h3 className="text-lg font-semibold text-text_color">{title}</h3>
      {onExport ? (
        <button
          type="button"
          onClick={onExport}
          className="rounded-full border border-darker_foregrund bg-white/90 px-3 py-1 text-xs font-semibold text-text_color hover:bg-white"
        >
          {exportLabel}
        </button>
      ) : null}
    </div>
  );
}

export function AnalysisModalTabPanels({
  activeTab,
  analysisData,
  costRows,
  summaryRows,
  monthlyRows,
  hasElectricityMonthly,
  hasGasMonthly,
  hasFuelMonthly,
  hasWaterMonthly,
  hasKwhColumns,
  hasKwColumns,
  hasGasColumns,
  hasFuelColumns,
  hasWaterColumns,
  hasFeeColumn,
  hasAnyCharts,
}) {
  return (
    <>
                {analysisData ? (
                  <details className="scroll-mt-2 shrink-0 rounded-xl border border-darker_foregrund/40 bg-background/60 text-left text-text_color">
                    <summary className="cursor-pointer select-none px-4 py-3 text-sm font-semibold hover:bg-foreground/40">
                      View full analysis data
                    </summary>
                    <div className="border-t border-darker_foregrund/30 px-4 py-3">
                      <p className="mb-2 text-xs text-text_color/70">
                        Raw job analysis response: <code className="text-text_color/90">data</code> maps
                        each utility to <code className="text-text_color/90">summary</code> and{" "}
                        <code className="text-text_color/90">monthly_rows</code>
                      </p>
                      <pre className="max-h-[min(50vh,28rem)] overflow-auto rounded-lg bg-foreground/70 p-3 text-xs leading-5 text-text_color">
                        {JSON.stringify(analysisData, null, 2)}
                      </pre>
                    </div>
                  </details>
                ) : null}

                {activeTab === "overview" ? (
                  <div className="grid shrink-0 gap-3 xl:grid-cols-[1.08fr_0.92fr]">
                    <section className={`${PANEL} min-h-[28rem] overflow-hidden bg-background/55 pb-6`}>
                      {costRows.length > 0 ? (
                        <AnalysisPlot
                          data={(() => {
                            const values = costRows.map((row) => row[1]);
                            const total = values.reduce((sum, v) => sum + Number(v || 0), 0);
                            const text = values.map((value) => {
                              const v = Number(value || 0);
                              const pct = total > 0 ? ((v / total) * 100).toFixed(1) : "0.0";
                              return `$${v.toLocaleString(undefined, {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0,
                              })} (${pct}%)`;
                            });
                            return [
                              {
                                type: "pie",
                                labels: costRows.map((row) => row[0]),
                                values,
                                text,
                                textinfo: "label+text",
                                textposition: "auto",
                                hovertemplate: "%{label}<br>%{value:$,.2f} (%{percent})<extra></extra>",
                                textfont: {
                                  size: CHART_FONT_SIZE,
                                  family: CHART_FONT_FAMILY,
                                  color: WHITE,
                                },
                                marker: {
                                  colors: costRows.map((_, idx) => PIE_COLORS[idx % PIE_COLORS.length]),
                                  line: { color: WHITE, width: 2 },
                                },
                                sort: false,
                              },
                            ];
                          })()}
                          layout={{
                            title: "Annual Utility Cost Breakdown",
                            margin: { t: 40, b: 80, l: 30, r: 30 },
                            font: {
                              family: CHART_FONT_FAMILY,
                              size: CHART_FONT_SIZE,
                              color: NAVY,
                            },
                            legend: {
                              orientation: "h",
                              x: 0.5,
                              xanchor: "center",
                              y: -0.15,
                              yanchor: "top",
                              traceorder: "normal",
                              font: {
                                size: CHART_FONT_SIZE,
                                color: NAVY,
                                family: CHART_FONT_FAMILY,
                              },
                            },
                          }}
                          className="h-full min-h-[28rem] w-full"
                          title="Annual Utility Cost Breakdown"
                          exportFileName="utility-cost-breakdown"
                        />
                      ) : (
                        <div className="flex h-full min-h-[28rem] items-center justify-center rounded-xl border border-darker_foregrund/40 bg-foreground/40 text-sm text-text_color/65">
                          No cost breakdown data is available yet.
                        </div>
                      )}
                    </section>

                    <section className={`${PANEL} flex min-h-[28rem] flex-col overflow-hidden bg-background/55`}>
                      <SectionHeader
                        title="Plant Energy Usage Summary"
                        onExport={() =>
                          downloadCsv(
                            "plant-energy-usage-summary.csv",
                            buildSummaryCsvRows(summaryRows),
                          )
                        }
                      />
                      <div className="min-h-0 flex-1 overflow-auto rounded-xl border border-darker_foregrund/60">
                        <table className="w-full text-left text-sm text-text_color">
                          <thead className="sticky top-0 bg-foreground/95">
                            <tr>
                              <th className="px-4 py-3 font-semibold">Source</th>
                              <th className="px-4 py-3 font-semibold">Usage</th>
                              <th className="px-4 py-3 font-semibold">Yearly cost</th>
                              <th className="px-4 py-3 font-semibold">Unit cost</th>
                            </tr>
                          </thead>
                          <tbody>
                            {summaryRows.map((row) => (
                              <tr
                                key={row.source}
                                className={`border-t border-darker_foregrund/40 ${
                                  row.isTotal ? "bg-foreground/55 font-semibold" : ""
                                }`}
                              >
                                <td className="px-4 py-3">{row.source}</td>
                                <td className="px-4 py-3">{row.usage}</td>
                                <td className="px-4 py-3">{row.yearlyCost}</td>
                                <td className="px-4 py-3">{row.unitCost}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </section>
                  </div>
                ) : null}

                {activeTab === "charts" ? (
                  hasAnyCharts ? (
                    <div className="grid shrink-0 gap-3 xl:grid-cols-2">
                    {hasElectricityMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <AnalysisPlot
                          data={buildLineChartData(
                            monthlyRows,
                            "month",
                            "kwh_usage",
                            "Electricity Consumption (kWh)",
                          )}
                          layout={{
                            title: "Electricity Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Electricity Consumption (kWh)", tickformat: ",.0f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Electricity Consumption"
                          exportFileName="electricity-consumption"
                        />
                      </section>
                    ) : null}

                    {hasElectricityMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <AnalysisPlot
                          data={buildLineChartData(
                            monthlyRows,
                            "month",
                            "kw_demand",
                            "Electricity Demand (kW)",
                          )}
                          layout={{
                            title: "Electricity Demand",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Electricity Demand (kW)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Electricity Demand"
                          exportFileName="electricity-demand"
                        />
                      </section>
                    ) : null}

                    {hasGasMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <AnalysisPlot
                          data={buildLineChartData(
                            monthlyRows,
                            "month",
                            "gas_mmbtu",
                            "Natural Gas Consumption (MMBtu)",
                          )}
                          layout={{
                            title: "Natural Gas Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Natural Gas Consumption (MMBtu)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Natural Gas Consumption"
                          exportFileName="natural-gas-consumption"
                        />
                      </section>
                    ) : null}

                    {hasFuelMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <AnalysisPlot
                          data={buildLineChartData(
                            monthlyRows,
                            "month",
                            "fuel_mmbtu",
                            "Fuel Consumption (MMBtu)",
                          )}
                          layout={{
                            title: "Fuel Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Fuel Consumption (MMBtu)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Fuel Consumption"
                          exportFileName="fuel-consumption"
                        />
                      </section>
                    ) : null}

                    {hasWaterMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <AnalysisPlot
                          data={buildLineChartData(
                            monthlyRows,
                            "month",
                            "water_kgal",
                            "Water Consumption (kGAL)",
                          )}
                          layout={{
                            title: "Water Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Water Consumption (kGAL)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Water Consumption"
                          exportFileName="water-usage"
                        />
                      </section>
                    ) : null}
                    </div>
                  ) : (
                    <div className="flex min-h-[12rem] shrink-0 items-center justify-center rounded-xl border border-darker_foregrund/40 bg-background/55 px-6 py-8 text-center text-sm text-text_color/65">
                      No monthly chart data is available yet.
                    </div>
                  )
                ) : null}

                {activeTab === "monthly" ? (
                  <section className={`${PANEL} flex min-h-[min(55dvh,32rem)] shrink-0 flex-col bg-background/55`}>
                    <SectionHeader
                      title="Plant Energy Usage By Month"
                      onExport={() =>
                        downloadCsv(
                          "plant-energy-usage-by-month.csv",
                          buildMonthlyCsvRows(
                            monthlyRows,
                            hasKwhColumns,
                            hasKwColumns,
                            hasGasColumns,
                            hasFuelColumns,
                            hasWaterColumns,
                            hasFeeColumn,
                          ),
                        )
                      }
                    />
                    <div className="min-h-0 flex-1 overflow-auto rounded-xl border border-darker_foregrund/60">
                      <table className="w-full min-w-[56rem] text-left text-sm text-text_color">
                        <thead className="sticky top-0 bg-foreground/95">
                          <tr>
                            <th className="px-4 py-3 font-semibold">Month</th>
                            {hasKwhColumns ? (
                              <>
                                <th className="px-4 py-3 font-semibold">Electricity Consumption (kWh)</th>
                                <th className="px-4 py-3 font-semibold">Electricity Consumption Charges ($)</th>
                              </>
                            ) : null}
                            {hasKwColumns ? (
                              <>
                                <th className="px-4 py-3 font-semibold">Electricity Demand (kW)</th>
                                <th className="px-4 py-3 font-semibold">Demand Charges ($)</th>
                              </>
                            ) : null}
                            {hasGasColumns ? (
                              <>
                                <th className="px-4 py-3 font-semibold">Natural Gas Consumption (MMBtu)</th>
                                <th className="px-4 py-3 font-semibold">Natural Gas Charges ($)</th>
                              </>
                            ) : null}
                            {hasFuelColumns ? (
                              <>
                                <th className="px-4 py-3 font-semibold">Fuel Consumption (MMBtu)</th>
                                <th className="px-4 py-3 font-semibold">Fuel Charges ($)</th>
                              </>
                            ) : null}
                            {hasWaterColumns ? (
                              <>
                                <th className="px-4 py-3 font-semibold">Water Consumption (kGAL)</th>
                                <th className="px-4 py-3 font-semibold">Water Charges ($)</th>
                              </>
                            ) : null}
                            {hasFeeColumn ? (
                              <th className="px-4 py-3 font-semibold">Electricity Fees ($)</th>
                            ) : null}
                          </tr>
                        </thead>
                        <tbody>
                          {monthlyRows.map((row) => (
                            <tr key={row.month} className="border-t border-darker_foregrund/40">
                              <td className="px-4 py-3">{row.month}</td>
                              {hasKwhColumns ? (
                                <>
                                  <td className="px-4 py-3">{formatNumber(row.kwh_usage, 0)}</td>
                                  <td className="px-4 py-3">{formatCurrency(row.kwh_cost)}</td>
                                </>
                              ) : null}
                              {hasKwColumns ? (
                                <>
                                  <td className="px-4 py-3">{formatNumber(row.kw_demand, 2)}</td>
                                  <td className="px-4 py-3">{formatCurrency(row.kw_cost)}</td>
                                </>
                              ) : null}
                              {hasGasColumns ? (
                                <>
                                  <td className="px-4 py-3">{formatNumber(row.gas_mmbtu, 2)}</td>
                                  <td className="px-4 py-3">{formatCurrency(row.gas_cost)}</td>
                                </>
                              ) : null}
                              {hasFuelColumns ? (
                                <>
                                  <td className="px-4 py-3">{formatNumber(row.fuel_mmbtu, 2)}</td>
                                  <td className="px-4 py-3">{formatCurrency(row.fuel_cost)}</td>
                                </>
                              ) : null}
                              {hasWaterColumns ? (
                                <>
                                  <td className="px-4 py-3">{formatNumber(row.water_kgal, 2)}</td>
                                  <td className="px-4 py-3">{formatCurrency(row.water_cost)}</td>
                                </>
                              ) : null}
                              {hasFeeColumn ? (
                                <td className="px-4 py-3">{formatCurrency(row.fee_cost)}</td>
                              ) : null}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>
                ) : null}
    </>
  );
}
