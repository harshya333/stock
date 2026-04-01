"use client";
import { useCallback, useEffect, useRef } from "react";
import type { ColorType, CrosshairMode, IChartApi, ISeriesApi, CandlestickData, LineData, HistogramData, Time } from "lightweight-charts";

export interface CandleData {
  time: string;
  timestamp: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  rsi?: number | null;
  ema_short?: number | null;
  ema_long?: number | null;
}

interface TradingChartSignal {
  time: string;
  timestamp: number;
  signal: string;
  price: number;
}

type CandleSeriesWithMarkers = ISeriesApi<"Candlestick"> & {
  setMarkers(markers: Array<{
    time: Time;
    position: "aboveBar" | "belowBar";
    color: string;
    shape: "arrowUp" | "arrowDown";
    text: string;
  }>): void;
};

interface TradingChartProps {
  candles: CandleData[];
  signals: TradingChartSignal[];
  height?: number;
}

export default function TradingChart({ candles, signals, height = 420 }: TradingChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<CandleSeriesWithMarkers | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const emaShortRef = useRef<ISeriesApi<"Line"> | null>(null);
  const emaLongRef = useRef<ISeriesApi<"Line"> | null>(null);
  const markersRef = useRef<Array<{ time: Time; position: "aboveBar" | "belowBar"; color: string; shape: "arrowUp" | "arrowDown"; text: string }>>([]);

  // Initialize chart
  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart: IChartApi | null = null;
    let isMounted = true;

    let handleResize: (() => void) | null = null;

    const initChart = async () => {
      const { createChart, ColorType, CrosshairMode, CandlestickSeries, HistogramSeries, LineSeries } = await import("lightweight-charts");

      if (!chartContainerRef.current || !isMounted) return;

      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: ColorType.Solid, color: "transparent" },
          textColor: "#9ca3af",
          fontSize: 11,
        },
        grid: {
          vertLines: { color: "rgba(55, 65, 81, 0.3)" },
          horzLines: { color: "rgba(55, 65, 81, 0.3)" },
        },
        crosshair: {
          mode: CrosshairMode.Normal,
          vertLine: { color: "rgba(251, 191, 36, 0.4)", labelBackgroundColor: "#f59e0b" },
          horzLine: { color: "rgba(251, 191, 36, 0.4)", labelBackgroundColor: "#f59e0b" },
        },
        rightPriceScale: {
          borderColor: "rgba(55, 65, 81, 0.5)",
          scaleMargins: { top: 0.05, bottom: 0.25 },
        },
        timeScale: {
          borderColor: "rgba(55, 65, 81, 0.5)",
          timeVisible: true,
          secondsVisible: false,
        },
        handleScroll: { vertTouchDrag: false },
      });

      if (!chart) {
        console.error("LightweightCharts returned an invalid chart instance:", chart);
        return;
      }

      const candleSeries = chart.addSeries(CandlestickSeries, {
        upColor: "#22c55e",
        downColor: "#ef4444",
        borderUpColor: "#22c55e",
        borderDownColor: "#ef4444",
        wickUpColor: "#22c55e",
        wickDownColor: "#ef4444",
      });

      const volumeSeries = chart.addSeries(HistogramSeries, {
        priceFormat: { type: "volume" },
        priceScaleId: "volume",
      });

      chart.priceScale("volume").applyOptions({
        scaleMargins: { top: 0.8, bottom: 0 },
      });

      const emaShortLine = chart.addSeries(LineSeries, {
        color: "#f59e0b",
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      });

      const emaLongLine = chart.addSeries(LineSeries, {
        color: "#8b5cf6",
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      });

      chartRef.current = chart;
      candleSeriesRef.current = candleSeries as CandleSeriesWithMarkers;
      volumeSeriesRef.current = volumeSeries;
      emaShortRef.current = emaShortLine;
      emaLongRef.current = emaLongLine;

      handleResize = () => {
        if (chartContainerRef.current && chart) {
          chart.applyOptions({ width: chartContainerRef.current.clientWidth });
        }
      };
      window.addEventListener("resize", handleResize);
    };

    initChart();

    return () => {
      isMounted = false;
      if (handleResize) {
        window.removeEventListener("resize", handleResize);
      }
      if (chart) {
        chart.remove();
      }
      chartRef.current = null;
    };
  }, []);

  // Update candle data
  const updateChartData = useCallback(() => {
    if (!candleSeriesRef.current || !candles.length) return;

    const candleData: CandlestickData[] = candles.map((c) => ({
      time: (c.timestamp) as Time,
      open: c.open,
      high: c.high,
      low: c.low,
      close: c.close,
    }));

    const volumeData: HistogramData[] = candles.map((c) => ({
      time: (c.timestamp) as Time,
      value: c.volume,
      color: c.close >= c.open ? "rgba(34, 197, 94, 0.25)" : "rgba(239, 68, 68, 0.25)",
    }));

    const emaShortData: LineData[] = candles
      .filter((c) => c.ema_short != null)
      .map((c) => ({ time: c.timestamp as Time, value: c.ema_short! }));

    const emaLongData: LineData[] = candles
      .filter((c) => c.ema_long != null)
      .map((c) => ({ time: c.timestamp as Time, value: c.ema_long! }));

    candleSeriesRef.current.setData(candleData);
    volumeSeriesRef.current?.setData(volumeData);
    emaShortRef.current?.setData(emaShortData);
    emaLongRef.current?.setData(emaLongData);

    // Build markers from signals
    const newMarkers = signals.map((s) => ({
      time: s.timestamp as Time,
      position: (s.signal === "BUY" ? "belowBar" : "aboveBar") as "belowBar" | "aboveBar",
      color: s.signal === "BUY" ? "#22c55e" : "#ef4444",
      shape: (s.signal === "BUY" ? "arrowUp" : "arrowDown") as "arrowUp" | "arrowDown",
      text: s.signal,
    }));

    // Sort markers by time
    newMarkers.sort((a, b) => (a.time as number) - (b.time as number));

    // Only update markers if they changed
    if (JSON.stringify(newMarkers) !== JSON.stringify(markersRef.current)) {
      markersRef.current = newMarkers;
      candleSeriesRef.current?.setMarkers(newMarkers);
    }

    chartRef.current?.timeScale().fitContent();
  }, [candles, signals]);

  useEffect(() => {
    updateChartData();
  }, [updateChartData]);

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border bg-muted/30">
        <div className="flex items-center gap-3">
          <span className="text-xs font-semibold text-foreground uppercase tracking-wider">Candlestick Chart</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-muted text-muted-foreground font-mono">5min</span>
        </div>
        <div className="flex items-center gap-3 text-[10px]">
          <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-amber-500 rounded" /> EMA 20</span>
          <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-violet-500 rounded" /> EMA 50</span>
        </div>
      </div>
      <div ref={chartContainerRef} style={{ height: `${height}px` }} />
    </div>
  );
}
