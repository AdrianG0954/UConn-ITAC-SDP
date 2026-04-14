"use client";

import { useEffect, useMemo, useRef, useState } from "react";

const PLOTLY_CDN_SRC = "https://cdn.plot.ly/plotly-2.35.2.min.js";

/** Exported PNG size (Plotly uses width×scale by height×scale). */
const EXPORT_WIDTH = 2400;
const EXPORT_HEIGHT = 1600;
const EXPORT_SCALE = 1;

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
          {
            autosize: true,
            paper_bgcolor: "rgba(0,0,0,0)",
            plot_bgcolor: "rgba(0,0,0,0)",
            font: {
              family: "Arial, Helvetica, sans-serif",
              size: 12,
              color: "#000E2F",
            },
            margin: { l: 70, r: 30, t: 50, b: 90 },
            xaxis: {
              automargin: true,
              tickangle: -45,
              gridcolor: "#E0E2E6",
              linecolor: "#000E2F",
              linewidth: 1,
              ...(layout?.xaxis || {}),
            },
            yaxis: {
              automargin: true,
              gridcolor: "#E0E2E6",
              linecolor: "#000E2F",
              linewidth: 1,
              title: {
                standoff: 18,
                ...(layout?.yaxis?.title || {}),
              },
              ...(layout?.yaxis || {}),
            },
            ...layout,
          },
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
    try {
      await window.Plotly.relayout(plotRef.current, {
        paper_bgcolor: "#ffffff",
        plot_bgcolor: "#ffffff",
      });
      await window.Plotly.downloadImage(plotRef.current, {
        format: "png",
        filename: exportFileName,
        width: EXPORT_WIDTH,
        height: EXPORT_HEIGHT,
        scale: EXPORT_SCALE,
      });
      await window.Plotly.relayout(plotRef.current, {
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
      });
    } catch (error) {
      console.error("Failed to export chart:", error);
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
        aria-label={typeof layout?.title === "string" ? layout.title : "Analysis chart"}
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
