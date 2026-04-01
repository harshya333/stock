import { useEffect, useState } from "react";

const API_BASE = "/api/trading-signal?XTransformPort=8000";

export interface SignalData {
  signal: "BUY" | "SELL" | "WAIT";
  is_new: boolean;
  price: number;
  timestamp: number;
  time: string;
  indicators: {
    rsi: number;
    rsi_prev: number;
    ema_short: number;
    ema_long: number;
    golden_cross: boolean;
    death_cross: boolean;
  };
  support_resistance: {
    support: number;
    resistance: number;
    pivot: number;
    tight_support: number;
    tight_resistance: number;
  };
  volume: {
    is_spike: boolean;
    current_volume: number;
    avg_volume: number;
    spike_ratio: number;
  };
  strength: number;
  reasons: string[];
  buy_score: number;
  sell_score: number;
  live_price: {
    symbol: string;
    exchange: string;
    price: number;
    open: number;
    high: number;
    low: number;
    change: number;
    change_percent: number;
    volume: number;
    timestamp: number;
    time: string;
  };
}

export interface CandleData {
  time: string;
  timestamp: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  rsi: number | null;
  ema_short: number | null;
  ema_long: number | null;
}

export interface StatusData {
  status: string;
  uptime: string;
  uptime_seconds: number;
  version: string;
  analysis_count: number;
  last_signal: string;
  last_price: number | null;
  last_analysis: string | null;
  configuration: Record<string, unknown>;
}

export interface HistoryData {
  total: number;
  signals: SignalData[];
}

export function useTradingSignal(interval = 5000) {
  const [signal, setSignal] = useState<SignalData | null>(null);
  const [candles, setCandles] = useState<CandleData[]>([]);
  const [status, setStatus] = useState<StatusData | null>(null);
  const [history, setHistory] = useState<HistoryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastFetch, setLastFetch] = useState<string>("");

  const fetchSignal = async () => {
    try {
      const res = await fetch(`${API_BASE}/signal`);
      if (!res.ok) throw new Error(`Signal API ${res.status}`);
      const data = await res.json();
      setSignal(data);
      setError(null);
      setLastFetch(new Date().toLocaleTimeString());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch signal");
    }
  };

  const fetchCandles = async () => {
    try {
      const res = await fetch(`${API_BASE}/data?count=100`);
      if (!res.ok) throw new Error(`Data API ${res.status}`);
      const data = await res.json();
      setCandles(data.candles || []);
    } catch (e) {
      // Silently fail for candles
    }
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/status`);
      if (!res.ok) throw new Error(`Status API ${res.status}`);
      const data = await res.json();
      setStatus(data);
    } catch (e) {
      // Silently fail for status
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await fetch(`${API_BASE}/history`);
      if (!res.ok) throw new Error(`History API ${res.status}`);
      const data = await res.json();
      setHistory(data);
    } catch {
      // Silently fail
    }
  };

  const fetchAll = async () => {
    setLoading(true);
    await Promise.all([fetchSignal(), fetchCandles(), fetchStatus(), fetchHistory()]);
    setLoading(false);
  };

  useEffect(() => {
    fetchAll();

    const timer = setInterval(async () => {
      await fetchSignal();
      // Fetch candles and history less frequently
      if (Math.random() < 0.2) {
        await fetchCandles();
        await fetchHistory();
      }
    }, interval);

    return () => clearInterval(timer);
  }, [interval]);

  return { signal, candles, status, history, loading, error, lastFetch, refetch: fetchAll };
}
