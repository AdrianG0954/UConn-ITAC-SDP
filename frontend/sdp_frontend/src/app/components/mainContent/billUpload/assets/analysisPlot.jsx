"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import {
  CHART_FONT_FAMILY,
  CHART_FONT_SIZE,
  GRID_COLOR,
  NAVY,
} from "./stages/analysisModalLogic.js";

const PLOTLY_CDN_SRC = "https://cdn.plot.ly/plotly-2.35.2.min.js";

/**
 * Exported PNG: 1200×800 @ scale 2 → 2400×1600 px (same as ITAC HTML).
 * Rasterization uses a hidden off-screen plot at this size so text matches the
 * export; the visible chart stays autosized and is not relayout’d on export.
 */
const EXPORT_WIDTH = 1200;
const EXPORT_HEIGHT = 800;
const EXPORT_SCALE = 2;

const LINE_MARGIN_DEFAULT = { l: 70, r: 30, t: 50, b: 90 };

function normalizeLayout(layout) {
  if (!layout || typeof layout.title !== "string") {
    return layout;
  }
  return {
    ...layout,
    title: {
      text: layout.title,
      font: {
        size: CHART_FONT_SIZE + 3,
        color: NAVY,
        family: CHART_FONT_FAMILY,
      },
    },
  };
}

/** ITAC line HTML sets axis title font explicitly; mirror when title is a string. */
function withItacAxisTitleFont(axis) {
  if (!axis || typeof axis.title !== "string") {
    return axis;
  }
  return {
    ...axis,
    title: {
      text: axis.title,
      font: {
        size: CHART_FONT_SIZE,
        color: NAVY,
        family: CHART_FONT_FAMILY,
      },
    },
  };
}

/**
 * Same object passed to Plotly.react for the on-screen chart (also used for off-screen export).
 * Axis defaults must merge after `layout` slices so partial xaxis/yaxis from callers do not
 * replace the full ITAC-style axis (spread order bug if `...layout` overwrote merged axes).
 */
function buildMergedLayout(layout) {
  const layoutMerged = normalizeLayout(layout) || {};
  const { xaxis: userX, yaxis: userY, ...restLayout } = layoutMerged;

  const xaxisMerged = {
    automargin: true,
    tickangle: -45,
    tickfont: { size: CHART_FONT_SIZE, color: NAVY, family: CHART_FONT_FAMILY },
    gridcolor: GRID_COLOR,
    linecolor: NAVY,
    linewidth: 1,
    ...(userX || {}),
  };

  const yaxisMerged = {
    automargin: true,
    tickfont: { size: CHART_FONT_SIZE, color: NAVY, family: CHART_FONT_FAMILY },
    gridcolor: GRID_COLOR,
    linecolor: NAVY,
    linewidth: 1,
    title: {
      standoff: 18,
      ...(userY?.title && typeof userY.title === "object" ? userY.title : {}),
    },
    ...(userY || {}),
  };

  return {
    autosize: true,
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    ...restLayout,
    margin: restLayout.margin ?? LINE_MARGIN_DEFAULT,
    font: restLayout.font ?? {
      family: CHART_FONT_FAMILY,
      size: CHART_FONT_SIZE,
      color: NAVY,
    },
    xaxis: withItacAxisTitleFont(xaxisMerged),
    yaxis: withItacAxisTitleFont(yaxisMerged),
  };
}

function loadPlotlyScript() {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Plotly can only load in the browser."));
  }

  if (window.Plotly) {
    return Promise.resolve(window.Plotly);
  }

  const existing = document.querySelector(`script[src="${PLOTLY_CDN_SRC}"]`);
  if (existing) {
    return new Promise((resolve, reject) => {
      existing.addEventListener("load", () => resolve(window.Plotly), { once: true });
      existing.addEventListener("error", () => reject(new Error("Failed to load Plotly.")), {
        once: true,
      });
    });
  }

  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = PLOTLY_CDN_SRC;
    script.async = true;
    script.onload = () => resolve(window.Plotly);
    script.onerror = () => reject(new Error("Failed to load Plotly."));
    document.head.appendChild(script);
  });
}

function AnalysisPlotCore({
  data,
  layout,
  config,
  className = "h-[22rem] w-full",
  loadingFallback = "Loading chart...",
  title = "Chart",
  exportFileName = "analysis-chart",
}) {
  const plotRef = useRef(null);
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    let cancelled = false;
    const el = plotRef.current;

    async function renderPlot() {
      try {
        const Plotly = await loadPlotlyScript();
        if (cancelled || !plotRef.current) return;

        await Plotly.react(
          plotRef.current,
          data,
          buildMergedLayout(layout),
          {
            displayModeBar: false,
            responsive: true,
            ...config,
          },
        );

        if (!cancelled) {
          setStatus("ready");
        }
      } catch (error) {
        console.error("Failed to render Plotly chart:", error);
        if (!cancelled) {
          setStatus("error");
        }
      }
    }

    renderPlot();

    return () => {
      cancelled = true;
      if (window.Plotly && el) {
        window.Plotly.purge(el);
      }
    };
  }, [config, data, layout]);

  async function exportChart() {
    if (!window.Plotly || !plotRef.current) return;

    const Plotly = window.Plotly;
    const hidden = document.createElement("div");
    hidden.setAttribute("aria-hidden", "true");
    hidden.style.cssText = `position:fixed;left:-10000px;top:0;width:${EXPORT_WIDTH}px;height:${EXPORT_HEIGHT}px;overflow:hidden;visibility:hidden;pointer-events:none`;

    let dataCopy;
    try {
      dataCopy = structuredClone(data);
    } catch {
      try {
        dataCopy = JSON.parse(JSON.stringify(data));
      } catch (e) {
        console.error("Failed to clone chart data for export:", e);
        return;
      }
    }

    /** Same as ITAC HTML: transparent paper/plot — PNG export keeps alpha, not forced white. */
    const exportLayout = {
      ...buildMergedLayout(layout),
      width: EXPORT_WIDTH,
      height: EXPORT_HEIGHT,
      autosize: false,
    };

    document.body.appendChild(hidden);

    try {
      await Plotly.newPlot(hidden, dataCopy, exportLayout, {
        displayModeBar: false,
        ...config,
        responsive: false,
      });
      await Plotly.downloadImage(hidden, {
        format: "png",
        filename: exportFileName,
        width: EXPORT_WIDTH,
        height: EXPORT_HEIGHT,
        scale: EXPORT_SCALE,
      });
    } catch (error) {
      console.error("Failed to export chart:", error);
    } finally {
      try {
        Plotly.purge(hidden);
      } catch {
        /* ignore */
      }
      hidden.remove();
    }
  }

  return (
    <div className={`relative ${className}`}>
      <button
        type="button"
        onClick={exportChart}
        disabled={status !== "ready"}
        className={`absolute right-3 top-3 z-10 rounded-full border px-3 py-1 text-xs font-semibold ${
          status === "ready"
            ? "cursor-pointer border-darker_foregrund bg-white/90 text-text_color hover:bg-white"
            : "cursor-not-allowed border-darker_foregrund/40 bg-white/50 text-text_color/40"
        }`}
      >
        Export PNG
      </button>
      <div
        ref={plotRef}
        className="h-full w-full"
        aria-label={
          typeof layout?.title === "string"
            ? layout.title
            : layout?.title && typeof layout.title === "object" && layout.title.text
              ? String(layout.title.text)
              : "Analysis chart"
        }
      />
      {status === "loading" ? (
        <div className="absolute inset-0 flex items-center justify-center rounded-xl bg-background/75 text-sm text-text_color/60">
          {loadingFallback}
        </div>
      ) : null}
      {status === "error" ? (
        <div className="absolute inset-0 flex items-center justify-center rounded-xl bg-background/90 px-6 text-center text-sm text-red-700">
          Unable to load {title.toLowerCase()}.
        </div>
      ) : null}
    </div>
  );
}

export default function AnalysisPlot(props) {
  const { data, layout, config } = props;
  const resetKey = useMemo(() => {
    try {
      return JSON.stringify({ data, layout, config });
    } catch {
      return "plot-config-unserializable";
    }
  }, [data, layout, config]);

  return <AnalysisPlotCore key={resetKey} {...props} />;
}
