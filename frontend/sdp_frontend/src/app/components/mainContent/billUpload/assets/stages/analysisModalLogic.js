/**
 * Pure helpers for utility analysis modal (CSV, row builders, chart data).
 *
 * Chart styling matches the ITAC standalone Plotly HTML (utility analysis reference):
 * ROYAL_BLUE / NAVY / WHITE, PIE_COLORS gradient, Arial + 12px in Plotly (PNG export
 * cannot embed Source Sans 3), grid #E0E2E6, line 2.5 / marker 7, title font size 15.
 */
export const ROYAL_BLUE = "#013ECD";
export const NAVY = "#000E2F";
export const WHITE = "#FFFFFF";
/** ITAC CSS --grey; available for UI copy if needed */
export const GREY = "#7C878E";

/** Plotly layout: Arial stack + 12px; export pipeline uses 1200×800 ×2 → 2400×1600. */
export const CHART_FONT_FAMILY = "Arial, Helvetica, sans-serif";
export const CHART_FONT_SIZE = 12;
/** ITAC line chart grid (and axis frame tone). */
export const GRID_COLOR = "#E0E2E6";

export const PIE_COLORS = [
  "#013ECD",
  "#2A63D6",
  "#5488DF",
  "#7DADE8",
  "#A6D2F1",
  "#C4DEF5",
  "#0029A0",
  "#001570",
];

export function formatNumber(value, digits = 2) {
  const numeric = Number(value ?? 0);
  return numeric.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatCurrency(value) {
  return `$${formatNumber(value, 2)}`;
}

export function utilityLabel(utilityKey) {
  return utilityKey
    .split("_")
    .map((part) => `${part.charAt(0).toUpperCase()}${part.slice(1)}`)
    .join(" ");
}

export function getUtilitySummary(data, utilityKey) {
  const utilityData = data?.[utilityKey];
  if (!utilityData || typeof utilityData !== "object") return {};
  return utilityData.summary || {};
}

export function formatDashIfZero(value, formatter) {
  const numeric = Number(value ?? 0);
  return numeric > 0 ? formatter(numeric) : "—";
}

export function downloadCsv(filename, rows) {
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

export function buildSummaryLineItems(data) {
  const hasUtility = (key) =>
    Object.prototype.hasOwnProperty.call(data || {}, key);
  const electricity = getUtilitySummary(data, "electricity");
  const gas = getUtilitySummary(data, "gas");
  const fuel = getUtilitySummary(data, "fuel");
  const water = getUtilitySummary(data, "water");
  const rows = [];

  if (hasUtility("electricity")) {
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

  if (hasUtility("electricity")) {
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

  if (hasUtility("gas")) {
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

  if (hasUtility("fuel")) {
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

  if (hasUtility("water")) {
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

export function buildCostBreakdownRows(data) {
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

export function buildSummaryRows(data) {
  const rows = buildSummaryLineItems(data);
  const hasUtility = (key) =>
    Object.prototype.hasOwnProperty.call(data || {}, key);
  const electricity = getUtilitySummary(data, "electricity");
  const totalFees = Number(electricity.Total_Fee_Charges ?? 0);

  if (hasUtility("electricity")) {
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

export function buildMergedMonthlyRows(data) {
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

export function buildLineChartData(rows, xKey, yKey, label) {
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

export function buildSummaryCsvRows(summaryRows) {
  return [
    ["Source", "Usage", "Yearly cost", "Unit cost"],
    ...summaryRows.map((row) => [row.source, row.usage, row.yearlyCost, row.unitCost]),
  ];
}

export function buildMonthlyCsvRows(monthlyRows, hasKwh, hasKw, hasGas, hasFuel, hasWater, hasFees) {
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
