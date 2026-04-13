"use client";

import { useState } from "react";
import { CloseIcon } from "@/svg_icons";
import HumanVerifyModalPortal from "../humanVerifyModalPortal";
import AnalysisPlot from "../analysisPlot";
import {
  LOAD_BLOCK,
  OVERLAY,
  PANEL,
} from "../humanVerifyModalTokens";

const ROYAL_BLUE = "#013ECD";
const NAVY = "#000E2F";
const WHITE = "#FFFFFF";
const PIE_COLORS = [
  "#013ECD",
  "#2A63D6",
  "#5488DF",
  "#7DADE8",
  "#A6D2F1",
  "#C4DEF5",
  "#0029A0",
  "#001570",
];

function formatNumber(value, digits = 2) {
  const numeric = Number(value ?? 0);
  return numeric.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function formatCurrency(value) {
  return `$${formatNumber(value, 2)}`;
}

function utilityLabel(utilityKey) {
  return utilityKey
    .split("_")
    .map((part) => `${part.charAt(0).toUpperCase()}${part.slice(1)}`)
    .join(" ");
}

function getUtilitySummary(data, utilityKey) {
  const utilityData = data?.[utilityKey];
  if (!utilityData || typeof utilityData !== "object") return {};
  return utilityData.summary || {};
}

function formatDashIfZero(value, formatter) {
  const numeric = Number(value ?? 0);
  return numeric > 0 ? formatter(numeric) : "—";
}

function downloadCsv(filename, rows) {
  const csv = rows
    .map((row) =>
      row
        .map((cell) => {
          const value = String(cell ?? "");
          const escaped = value.replaceAll('"', '""');
          return /[",\n]/.test(escaped) ? `"${escaped}"` : escaped;
        })
        .join(","),
    )
    .join("\n");

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const href = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(href);
}

function buildSummaryLineItems(data) {
  const electricity = getUtilitySummary(data, "electricity");
  const gas = getUtilitySummary(data, "gas");
  const fuel = getUtilitySummary(data, "fuel");
  const water = getUtilitySummary(data, "water");
  const rows = [];

  if ((electricity?.Total_Consumption_Charges ?? 0) > 0) {
    rows.push({
      source: "Electricity consumption",
      usage: `${formatNumber(electricity.Total_kWh ?? 0, 0)} kWh`,
      yearlyCostValue: Number(electricity.Total_Consumption_Charges ?? 0),
      yearlyCost: formatCurrency(electricity.Total_Consumption_Charges ?? 0),
      unitCost: formatDashIfZero(
        electricity.Consumption_Rate_per_kWh,
        (value) => `$${formatNumber(value, 4)}`,
      ),
    });
  }

  if ((electricity?.Total_Demand_Charges ?? 0) > 0) {
    rows.push({
      source: "Electricity demand",
      usage: `${formatNumber(electricity.Total_kW ?? 0, 2)} kW`,
      yearlyCostValue: Number(electricity.Total_Demand_Charges ?? 0),
      yearlyCost: formatCurrency(electricity.Total_Demand_Charges ?? 0),
      unitCost: formatDashIfZero(
        electricity.Demand_Rate_per_kW,
        (value) => `$${formatNumber(value, 2)}`,
      ),
    });
  }

  if ((gas?.Total_Supply_Charges ?? 0) > 0) {
    rows.push({
      source: "Natural Gas Consumption",
      usage: `${formatNumber(gas.Total_MMBtu ?? 0, 2)} MMBtu`,
      yearlyCostValue: Number(gas.Total_Supply_Charges ?? 0),
      yearlyCost: formatCurrency(gas.Total_Supply_Charges ?? 0),
      unitCost: formatDashIfZero(
        gas.Gas_Rate_per_MMBtu,
        (value) => `$${formatNumber(value, 2)}`,
      ),
    });
  }

  if ((fuel?.Total_Supply_Charges ?? 0) > 0) {
    rows.push({
      source: "Fuel Consumption",
      usage: `${formatNumber(fuel.Total_MMBtu ?? 0, 2)} MMBtu`,
      yearlyCostValue: Number(fuel.Total_Supply_Charges ?? 0),
      yearlyCost: formatCurrency(fuel.Total_Supply_Charges ?? 0),
      unitCost: formatDashIfZero(
        fuel.Gas_Rate_per_MMBtu,
        (value) => `$${formatNumber(value, 2)}`,
      ),
    });
  }

  if ((water?.Total_Water_Charges ?? 0) > 0) {
    rows.push({
      source: "Water Consumption",
      usage: `${formatNumber(water.Total_kGAL ?? 0, 2)} kGAL`,
      yearlyCostValue: Number(water.Total_Water_Charges ?? 0),
      yearlyCost: formatCurrency(water.Total_Water_Charges ?? 0),
      unitCost: formatDashIfZero(
        water.Water_Rate_per_kGAL,
        (value) => `$${formatNumber(value, 2)}`,
      ),
    });
  }

  for (const [utilityKey, utilityData] of Object.entries(data || {})) {
    if (["electricity", "gas", "fuel", "water"].includes(utilityKey)) continue;
    const summary = utilityData?.summary || {};

    const usageValue =
      summary?.Total_MMBtu ??
      summary?.Total_kGAL ??
      summary?.Total_kWh ??
      summary?.Total_Usage ??
      0;
    const usageUnit =
      summary?.Total_MMBtu != null
        ? "MMBtu"
        : summary?.Total_kGAL != null
          ? "kGAL"
          : summary?.Total_kWh != null
            ? "kWh"
            : "";
    const yearlyCostValue =
      Number(summary?.Total_Supply_Charges ?? 0) +
      Number(summary?.Total_Consumption_Charges ?? 0) +
      Number(summary?.Total_Demand_Charges ?? 0) +
      Number(summary?.Total_Water_Charges ?? 0);
    const rateValue =
      summary?.Fuel_Rate_per_MMBtu ??
      summary?.Gas_Rate_per_MMBtu ??
      summary?.Water_Rate_per_kGAL ??
      summary?.Consumption_Rate_per_kWh ??
      summary?.Supply_Rate_per_kWh;
    const rateLabel =
      summary?.Fuel_Rate_per_MMBtu != null || summary?.Gas_Rate_per_MMBtu != null
        ? " / MMBtu"
        : summary?.Water_Rate_per_kGAL != null
          ? " / kGAL"
          : " / kWh";

    rows.push({
      source: utilityLabel(utilityKey),
      usage: usageUnit ? `${formatNumber(usageValue, 2)} ${usageUnit}` : "—",
      yearlyCostValue,
      yearlyCost: yearlyCostValue > 0 ? formatCurrency(yearlyCostValue) : "—",
      unitCost: formatDashIfZero(
        rateValue,
        (value) => `$${formatNumber(value, 2)}${rateLabel}`,
      ),
    });
  }

  return rows;
}

function buildCostBreakdownRows(data) {
  const rows = [];
  const electricity = getUtilitySummary(data, "electricity");
  const gas = getUtilitySummary(data, "gas");
  const fuel = getUtilitySummary(data, "fuel");
  const water = getUtilitySummary(data, "water");

  const feeTotal = Number(electricity.Total_Fee_Charges ?? 0);
  if (feeTotal > 0) {
    rows.push(["Electricity Fees", feeTotal]);
  }

  if ((electricity.Total_Consumption_Charges ?? 0) > 0) {
    rows.push(["Electricity Consumption", Number(electricity.Total_Consumption_Charges ?? 0)]);
  }
  if ((electricity.Total_Demand_Charges ?? 0) > 0) {
    rows.push(["Electricity Demand", Number(electricity.Total_Demand_Charges ?? 0)]);
  }
  if ((gas.Total_Supply_Charges ?? 0) > 0) {
    rows.push(["Gas", Number(gas.Total_Supply_Charges ?? 0)]);
  }
  if ((fuel.Total_Supply_Charges ?? 0) > 0) {
    rows.push(["Fuel", Number(fuel.Total_Supply_Charges ?? 0)]);
  }
  if ((water.Total_Water_Charges ?? 0) > 0) {
    rows.push(["Water", Number(water.Total_Water_Charges ?? 0)]);
  }

  return rows;
}

function buildSummaryRows(data) {
  const rows = buildSummaryLineItems(data);
  const electricity = getUtilitySummary(data, "electricity");
  const totalFees = Number(electricity.Total_Fee_Charges ?? 0);

  if (totalFees > 0) {
    rows.push({
      source: "Electricity Fees",
      usage: "—",
      yearlyCostValue: totalFees,
      yearlyCost: formatCurrency(totalFees),
      unitCost: "—",
    });
  }

  const totalYearlyCost = rows.reduce(
    (sum, row) => sum + Number(row.yearlyCostValue ?? 0),
    0,
  );

  if (rows.length > 0) {
    rows.push({
      source: "Total",
      usage: "—",
      yearlyCostValue: totalYearlyCost,
      yearlyCost: formatCurrency(totalYearlyCost),
      unitCost: "—",
      isTotal: true,
    });
  }

  return rows;
}

function buildMergedMonthlyRows(data) {
  const byMonth = new Map();

  for (const [utilityKey, utilityData] of Object.entries(data || {})) {
    const rows = Array.isArray(utilityData?.monthly_rows) ? utilityData.monthly_rows : [];

    for (const row of rows) {
      const monthKey = row.month || row.billing_period_end_date || "Unknown";
      const existing = byMonth.get(monthKey) || {
        month: row.month || "Unknown",
        billing_period_end_date: row.billing_period_end_date || "",
        sort_key: row.billing_period_end_date
          ? new Date(row.billing_period_end_date).getTime() || 0
          : 0,
        kwh_usage: 0,
        kwh_cost: 0,
        kw_demand: 0,
        kw_cost: 0,
        gas_mmbtu: 0,
        gas_cost: 0,
        fuel_mmbtu: 0,
        fuel_cost: 0,
        water_kgal: 0,
        water_cost: 0,
        fee_cost: 0,
      };

      if (utilityKey === "electricity") {
        existing.kwh_usage += Number(row.kwh_usage ?? 0);
        existing.kwh_cost += Number(row.kwh_cost ?? 0);
        existing.kw_demand += Number(row.kw_demand ?? 0);
        existing.kw_cost += Number(row.kw_cost ?? 0);
        existing.fee_cost += Number(row.fee_cost ?? 0);
      } else if (utilityKey === "gas") {
        existing.gas_mmbtu += Number(row.mmbtu_usage ?? 0);
        existing.gas_cost += Number(row.gas_cost ?? 0);
      } else if (utilityKey === "fuel") {
        existing.fuel_mmbtu += Number(row.mmbtu_usage ?? 0);
        existing.fuel_cost += Number(row.gas_cost ?? 0);
      } else if (utilityKey === "water") {
        existing.water_kgal += Number(row.kgal_usage ?? 0);
        existing.water_cost += Number(row.water_cost ?? 0);
      }

      byMonth.set(monthKey, existing);
    }
  }

  return [...byMonth.values()].sort((a, b) => a.sort_key - b.sort_key);
}

function buildLineChartData(rows, xKey, yKey, label) {
  return [
    {
      type: "scatter",
      mode: "lines+markers",
      x: rows.map((row) => row[xKey]),
      y: rows.map((row) => row[yKey]),
      line: { color: ROYAL_BLUE, width: 2.5 },
      marker: { color: ROYAL_BLUE, size: 7 },
      hovertemplate: `%{x}<br>${label}: %{y:,.2f}<extra></extra>`,
    },
  ];
}

function buildSummaryCsvRows(summaryRows) {
  return [
    ["Source", "Usage", "Yearly cost", "Unit cost"],
    ...summaryRows.map((row) => [row.source, row.usage, row.yearlyCost, row.unitCost]),
  ];
}

function buildMonthlyCsvRows(monthlyRows, hasKwh, hasKw, hasGas, hasFuel, hasWater, hasFees) {
  const header = ["Month"];
  if (hasKwh) header.push("Electricity Consumption (kWh)", "Electricity Consumption Charges ($)");
  if (hasKw) header.push("Electricity Demand (kW)", "Demand Charges ($)");
  if (hasGas) header.push("Natural Gas Consumption (MMBtu)", "Natural Gas Charges ($)");
  if (hasFuel) header.push("Fuel Consumption (MMBtu)", "Fuel Charges ($)");
  if (hasWater) header.push("Water Consumption (kGAL)", "Water Charges ($)");
  if (hasFees) header.push("Electricity Fees ($)");

  return [
    header,
    ...monthlyRows.map((row) => {
      const cells = [row.month];
      if (hasKwh) cells.push(formatNumber(row.kwh_usage, 0), formatCurrency(row.kwh_cost));
      if (hasKw) cells.push(formatNumber(row.kw_demand, 2), formatCurrency(row.kw_cost));
      if (hasGas) cells.push(formatNumber(row.gas_mmbtu, 2), formatCurrency(row.gas_cost));
      if (hasFuel) cells.push(formatNumber(row.fuel_mmbtu, 2), formatCurrency(row.fuel_cost));
      if (hasWater) cells.push(formatNumber(row.water_kgal, 2), formatCurrency(row.water_cost));
      if (hasFees) cells.push(formatCurrency(row.fee_cost));
      return cells;
    }),
  ];
}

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
                      <SectionHeader title="Utility Cost Breakdown" />
                      {costRows.length > 0 ? (
                        <AnalysisPlot
                          data={(() => {
                            const values = costRows.map((row) => row[1]);
                            const total = values.reduce((sum, value) => sum + Number(value || 0), 0);
                            const text = values.map((value) => {
                              return `$${Number(value || 0).toLocaleString(undefined, {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0,
                              })}`;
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
                                marker: {
                                  colors: costRows.map((_, idx) => PIE_COLORS[idx % PIE_COLORS.length]),
                                  line: { color: WHITE, width: 2 },
                                },
                                sort: false,
                              },
                            ];
                          })()}
                          layout={{
                            title: "Utility Cost Breakdown",
                            margin: { l: 30, r: 30, t: 48, b: 80 },
                            font: { family: "Arial, Helvetica, sans-serif", size: 12, color: NAVY },
                            legend: {
                              orientation: "h",
                              x: 0.5,
                              xanchor: "center",
                              y: -0.12,
                              yanchor: "top",
                            },
                          }}
                          className="h-full min-h-[28rem] w-full"
                          title="Utility Cost Breakdown"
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
                        <SectionHeader title="Electricity Consumption" />
                        <AnalysisPlot
                          data={buildLineChartData(monthlyRows, "month", "kwh_usage", "Usage")}
                          layout={{
                            title: "Electricity Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "kWh", tickformat: ",.0f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Electricity Consumption"
                          exportFileName="electricity-consumption"
                        />
                      </section>
                    ) : null}

                    {hasElectricityMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <SectionHeader title="Electricity Demand" />
                        <AnalysisPlot
                          data={buildLineChartData(monthlyRows, "month", "kw_demand", "Usage")}
                          layout={{
                            title: "Electricity Demand",
                            xaxis: { title: "Month" },
                            yaxis: { title: "kW", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Electricity Demand"
                          exportFileName="electricity-demand"
                        />
                      </section>
                    ) : null}

                    {hasGasMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <SectionHeader title="Natural Gas Consumption" />
                        <AnalysisPlot
                          data={buildLineChartData(monthlyRows, "month", "gas_mmbtu", "Usage")}
                          layout={{
                            title: "Natural Gas Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Gas Usage (MMBtu)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Natural Gas Consumption"
                          exportFileName="natural-gas-consumption"
                        />
                      </section>
                    ) : null}

                    {hasFuelMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <SectionHeader title="Fuel Consumption" />
                        <AnalysisPlot
                          data={buildLineChartData(monthlyRows, "month", "fuel_mmbtu", "Usage")}
                          layout={{
                            title: "Fuel Consumption",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Fuel Usage (MMBtu)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Fuel Consumption"
                          exportFileName="fuel-consumption"
                        />
                      </section>
                    ) : null}

                    {hasWaterMonthly ? (
                      <section className={`${PANEL} min-h-[20rem] overflow-hidden bg-background/55 pb-6`}>
                        <SectionHeader title="Water Usage" />
                        <AnalysisPlot
                          data={buildLineChartData(monthlyRows, "month", "water_kgal", "Usage")}
                          layout={{
                            title: "Water Usage",
                            xaxis: { title: "Month" },
                            yaxis: { title: "Water Usage (kGAL)", tickformat: ",.2f" },
                          }}
                          className="h-full min-h-[18rem] w-full"
                          title="Water Usage"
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
              </div>
            )}
          </section>
        </div>
      </div>
    </HumanVerifyModalPortal>
  );
}
