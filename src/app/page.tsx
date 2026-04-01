"use client";

import { useEffect, useMemo } from "react";
import {
  Activity,
  ArrowDown,
  ArrowUp,
  BarChart3,
  Bell,
  Clock,
  Download,
  Gauge,
  History,
  RefreshCw,
  Shield,
  Signal,
  TrendingDown,
  TrendingUp,
  Zap,
  Wifi,
  WifiOff,
} from "lucide-react";

import { useTradingSignal, type CandleData, type SignalData } from "@/hooks/useTradingSignal";
import TradingChart from "@/components/dashboard/TradingChart";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";

// ── Helper Components ──

function PulseDot({ color }: { color: string }) {
  return (
    <span className="relative flex h-2.5 w-2.5">
      <span
        className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${color}`}
      />
      <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${color}`} />
    </span>
  );
}

function SignalBadge({ signal, isNew }: { signal: string; isNew: boolean }) {
  const config = {
    BUY: {
      bg: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
      dot: "bg-emerald-500",
      icon: <TrendingUp className="w-5 h-5" />,
      glow: "shadow-emerald-500/20 shadow-lg",
    },
    SELL: {
      bg: "bg-red-500/15 text-red-400 border-red-500/30",
      dot: "bg-red-500",
      icon: <TrendingDown className="w-5 h-5" />,
      glow: "shadow-red-500/20 shadow-lg",
    },
    WAIT: {
      bg: "bg-amber-500/10 text-amber-400 border-amber-500/20",
      dot: "bg-amber-500",
      icon: <Clock className="w-5 h-5" />,
      glow: "",
    },
  };
  const c = config[signal as keyof typeof config] || config.WAIT;
  return (
    <div className={`flex items-center gap-2 px-4 py-2 rounded-xl border ${c.bg} ${c.glow} transition-all`}>
      {isNew && <PulseDot color={c.dot} />}
      {c.icon}
      <span className="text-lg font-bold tracking-wide">{signal}</span>
      {isNew && <Badge variant="outline" className="text-[10px] px-1.5 py-0 border-current/30">NEW</Badge>}
    </div>
  );
}

function MetricCard({ title, value, subtitle, icon: Icon, color, children }: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ElementType;
  color: string;
  children?: React.ReactNode;
}) {
  return (
    <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
      <CardContent className="p-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-[11px] uppercase tracking-wider text-muted-foreground font-medium">{title}</span>
          <div className={`p-1.5 rounded-lg ${color}`}>
            <Icon className="w-3.5 h-3.5" />
          </div>
        </div>
        <div className="text-2xl font-bold font-mono tracking-tight">{value}</div>
        {subtitle && <p className="text-[11px] text-muted-foreground mt-0.5">{subtitle}</p>}
        {children}
      </CardContent>
    </Card>
  );
}

function RsiGauge({ value }: { value: number }) {
  const angle = ((value - 0) / 100) * 180;
  const color =
    value > 70 ? "#ef4444" : value < 30 ? "#22c55e" : value > 55 ? "#f59e0b" : value < 45 ? "#f97316" : "#6b7280";

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative w-24 h-12 overflow-hidden">
        {/* Background arc */}
        <svg viewBox="0 0 100 50" className="w-full h-full">
          <defs>
            <linearGradient id="rsiGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#22c55e" />
              <stop offset="40%" stopColor="#f59e0b" />
              <stop offset="70%" stopColor="#ef4444" />
            </linearGradient>
          </defs>
          <path d="M 5 48 A 45 45 0 0 1 95 48" fill="none" stroke="rgba(55,65,81,0.4)" strokeWidth="6" strokeLinecap="round" />
          <path d="M 5 48 A 45 45 0 0 1 95 48" fill="none" stroke="url(#rsiGrad)" strokeWidth="6" strokeLinecap="round"
            strokeDasharray="141.4" strokeDashoffset={141.4 - (angle / 180) * 141.4} />
        </svg>
      </div>
      <span className="text-xl font-bold font-mono" style={{ color }}>{value.toFixed(1)}</span>
      <span className="text-[10px] text-muted-foreground">RSI (14)</span>
    </div>
  );
}

function StrengthMeter({ strength }: { strength: number }) {
  const colors = ["bg-gray-600", "bg-amber-500", "bg-amber-400", "bg-orange-500", "bg-red-500"];
  return (
    <div className="flex flex-col gap-1">
      <div className="flex gap-1">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className={`h-2 flex-1 rounded-full transition-colors duration-300 ${i <= strength ? colors[strength] : "bg-gray-800"}`}
          />
        ))}
      </div>
      <span className="text-[10px] text-muted-foreground text-center">{strength}/4</span>
    </div>
  );
}

function SignalHistoryList({ signals }: { signals: SignalData[] }) {
  if (!signals || signals.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
        <History className="w-8 h-8 mb-2 opacity-30" />
        <span className="text-sm">No signals generated yet</span>
      </div>
    );
  }

  return (
    <ScrollArea className="h-[280px]">
      <div className="space-y-2 pr-2">
        {signals.slice(0, 20).map((s, i) => (
          <div
            key={`${s.timestamp}-${i}`}
            className={`flex items-center gap-3 p-2.5 rounded-lg border transition-colors ${
              s.signal === "BUY"
                ? "border-emerald-500/20 bg-emerald-500/5"
                : "border-red-500/20 bg-red-500/5"
            }`}
          >
            <div
              className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                s.signal === "BUY" ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400"
              }`}
            >
              {s.signal === "BUY" ? <ArrowUp className="w-4 h-4" /> : <ArrowDown className="w-4 h-4" />}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className={`font-bold text-sm ${s.signal === "BUY" ? "text-emerald-400" : "text-red-400"}`}>
                  {s.signal}
                </span>
                <span className="font-mono text-sm text-foreground">{"\u20B9"}{s.price.toLocaleString()}</span>
              </div>
              <div className="text-[10px] text-muted-foreground mt-0.5">
                {s.time} {"\u2022"} RSI: {s.indicators?.rsi?.toFixed(1) ?? "N/A"} {"\u2022"} Vol: {s.volume?.spike_ratio}x
              </div>
              {s.reasons?.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1">
                  {s.reasons.slice(0, 2).map((r, ri) => (
                    <Badge key={ri} variant="secondary" className="text-[9px] px-1.5 py-0 h-4">
                      {r}
                    </Badge>
                  ))}
                </div>
              )}
            </div>
            <div className="text-right shrink-0">
              <StrengthMeter strength={s.strength} />
            </div>
          </div>
        ))}
      </div>
    </ScrollArea>
  );
}

function PriceChangeIndicator({ change, changePercent }: { change: number; changePercent: number }) {
  const isPositive = change >= 0;
  return (
    <div className={`flex items-center gap-1 text-sm font-mono ${isPositive ? "text-emerald-400" : "text-red-400"}`}>
      {isPositive ? <ArrowUp className="w-3.5 h-3.5" /> : <ArrowDown className="w-3.5 h-3.5" />}
      <span>{Math.abs(change).toFixed(2)}</span>
      <span className="text-xs">({Math.abs(changePercent).toFixed(2)}%)</span>
    </div>
  );
}

// ── Main Page ──

export default function Home() {
  const { signal, candles, status, history, loading, error, lastFetch, refetch } = useTradingSignal(5000);

  // Convert history signals for chart markers
  const chartSignals = useMemo(() => {
    const all: Array<{ time: string; timestamp: number; signal: string; price: number }> = [];
    if (history?.signals) {
      history.signals.forEach((s) => all.push({ time: s.time, timestamp: s.timestamp, signal: s.signal, price: s.price }));
    }
    if (signal && signal.signal !== "WAIT") {
      all.push({ time: signal.time, timestamp: signal.timestamp, signal: signal.signal, price: signal.price });
    }
    // Deduplicate
    const seen = new Set<number>();
    return all.filter((s) => {
      if (seen.has(s.timestamp)) return false;
      seen.add(s.timestamp);
      return true;
    });
  }, [history, signal]);

  const isOnline = !error;
  const livePrice = signal?.live_price;
  const indicators = signal?.indicators;
  const sr = signal?.support_resistance;
  const vol = signal?.volume;

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* ── Header ── */}
      <header className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-md">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight leading-none">Algo Trading Signals</h1>
              <p className="text-[10px] text-muted-foreground leading-none mt-0.5">
                {livePrice?.symbol ?? "NIFTY"} {"\u2022"} {livePrice?.exchange ?? "NSE"} {"\u2022"} Signal Generation System
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {/* Connection Status */}
            <div className={`flex items-center gap-1.5 text-xs ${isOnline ? "text-emerald-400" : "text-red-400"}`}>
              {isOnline ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{isOnline ? "Live" : "Offline"}</span>
            </div>
            {/* Last Update */}
            <div className="text-[11px] text-muted-foreground hidden sm:block">
              Updated: {lastFetch || "--:--:--"}
            </div>
            {/* Refresh */}
            <button
              onClick={refetch}
              className="p-1.5 rounded-lg hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
              title="Refresh"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </div>
      </header>

      {/* ── Main Content ── */}
      <main className="max-w-[1440px] mx-auto px-4 sm:px-6 py-4 space-y-4 pb-24">
        {/* Error Banner */}
        {error && (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
            <WifiOff className="w-4 h-4 shrink-0" />
            <span>Backend service unavailable. Attempting to reconnect...</span>
          </div>
        )}

        {/* ── Top Row: Price + Signal + Key Metrics ── */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* Live Price Card */}
          <Card className="lg:col-span-3 border-border/60 bg-gradient-to-br from-card to-muted/20">
            <CardHeader className="pb-2 pt-4 px-4">
              <CardDescription className="text-[11px] uppercase tracking-wider">Live Price</CardDescription>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              {loading && !livePrice ? (
                <Skeleton className="h-12 w-40 mb-2" />
              ) : (
                <>
                  <div className="text-3xl font-bold font-mono tracking-tight">
                    {"\u20B9"}{(livePrice?.price ?? signal?.price ?? 0).toLocaleString()}
                  </div>
                  {livePrice && (
                    <PriceChangeIndicator change={livePrice.change} changePercent={livePrice.change_percent} />
                  )}
                </>
              )}
              <Separator className="my-3" />
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div>
                  <span className="text-muted-foreground">Open</span>
                  <div className="font-mono font-medium">{livePrice ? livePrice.open.toLocaleString() : "--"}</div>
                </div>
                <div>
                  <span className="text-muted-foreground">High</span>
                  <div className="font-mono font-medium text-emerald-400">{livePrice ? livePrice.high.toLocaleString() : "--"}</div>
                </div>
                <div>
                  <span className="text-muted-foreground">Low</span>
                  <div className="font-mono font-medium text-red-400">{livePrice ? livePrice.low.toLocaleString() : "--"}</div>
                </div>
                <div>
                  <span className="text-muted-foreground">Volume</span>
                  <div className="font-mono font-medium">{livePrice ? (livePrice.volume / 1000).toFixed(1) + "K" : "--"}</div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Signal Card */}
          <Card className={`lg:col-span-5 border-border/60`}>
            <CardHeader className="pb-2 pt-4 px-4">
              <div className="flex items-center justify-between">
                <CardDescription className="text-[11px] uppercase tracking-wider">Trading Signal</CardDescription>
                <Badge variant="outline" className="text-[10px] px-1.5 py-0">
                  {status?.analysis_count ?? 0} analyses
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              {loading && !signal ? (
                <div className="space-y-3">
                  <Skeleton className="h-14 w-full" />
                  <Skeleton className="h-6 w-full" />
                </div>
              ) : signal ? (
                <>
                  <div className="flex items-center justify-center py-2">
                    <SignalBadge signal={signal.signal} isNew={signal.is_new} />
                  </div>
                  {/* Strength */}
                  <div className="mt-3 flex items-center gap-3">
                    <span className="text-[11px] text-muted-foreground">Strength</span>
                    <div className="flex-1">
                      <StrengthMeter strength={signal.strength} />
                    </div>
                  </div>
                  {/* Score Bars */}
                  <div className="grid grid-cols-2 gap-3 mt-3">
                    <div>
                      <div className="flex justify-between text-[11px] mb-1">
                        <span className="text-emerald-400">BUY Score</span>
                        <span className="font-mono">{signal.buy_score}/4</span>
                      </div>
                      <Progress value={signal.buy_score * 25} className="h-1.5" />
                    </div>
                    <div>
                      <div className="flex justify-between text-[11px] mb-1">
                        <span className="text-red-400">SELL Score</span>
                        <span className="font-mono">{signal.sell_score}/4</span>
                      </div>
                      <Progress value={signal.sell_score * 25} className="h-1.5" />
                    </div>
                  </div>
                  {/* Reasons */}
                  {signal.reasons?.length > 0 && signal.signal !== "WAIT" && (
                    <div className="mt-3 p-2.5 rounded-lg bg-muted/40 border border-border/40">
                      <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Reasons</span>
                      <div className="flex flex-wrap gap-1 mt-1.5">
                        {signal.reasons.map((r, i) => (
                          <Badge key={i} variant="secondary" className="text-[10px] font-normal">
                            {r}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              ) : null}
            </CardContent>
          </Card>

          {/* RSI + EMA Card */}
          <div className="lg:col-span-4 space-y-4">
            {/* RSI Gauge */}
            <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-[11px] uppercase tracking-wider text-muted-foreground">RSI (14)</span>
                    {indicators ? (
                      <div className="flex items-center gap-2 mt-1">
                        <span className={`text-2xl font-bold font-mono ${
                          indicators.rsi > 70 ? "text-red-400" : indicators.rsi < 30 ? "text-emerald-400" : "text-foreground"
                        }`}>
                          {indicators.rsi.toFixed(1)}
                        </span>
                        <span className="text-xs text-muted-foreground">
                          {indicators.rsi > indicators.rsi_prev ? (
                            <ArrowUp className="w-3 h-3 text-emerald-400 inline" />
                          ) : (
                            <ArrowDown className="w-3 h-3 text-red-400 inline" />
                          )}
                        </span>
                      </div>
                    ) : (
                      <Skeleton className="h-8 w-20 mt-1" />
                    )}
                  </div>
                  <RsiGauge value={indicators?.rsi ?? 50} />
                </div>
                <div className="flex justify-between text-[10px] text-muted-foreground mt-1 px-1">
                  <span>Oversold (&lt;30)</span>
                  <span>Neutral</span>
                  <span>Overbought (&gt;70)</span>
                </div>
              </CardContent>
            </Card>

            {/* EMA Values */}
            <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
              <CardContent className="p-4">
                <span className="text-[11px] uppercase tracking-wider text-muted-foreground">Moving Averages</span>
                {indicators ? (
                  <div className="grid grid-cols-2 gap-3 mt-2">
                    <div className="p-2 rounded-lg bg-amber-500/5 border border-amber-500/10">
                      <div className="text-[10px] text-amber-400/70">EMA 20</div>
                      <div className="text-lg font-bold font-mono">{"\u20B9"}{indicators.ema_short.toLocaleString()}</div>
                    </div>
                    <div className="p-2 rounded-lg bg-violet-500/5 border border-violet-500/10">
                      <div className="text-[10px] text-violet-400/70">EMA 50</div>
                      <div className="text-lg font-bold font-mono">{"\u20B9"}{indicators.ema_long.toLocaleString()}</div>
                    </div>
                    <div className="col-span-2 flex items-center gap-2 text-xs">
                      {indicators.golden_cross && (
                        <Badge className="bg-emerald-500/15 text-emerald-400 border-emerald-500/20 hover:bg-emerald-500/20 text-[10px]">
                          <Zap className="w-3 h-3 mr-1" /> Golden Cross
                        </Badge>
                      )}
                      {indicators.death_cross && (
                        <Badge className="bg-red-500/15 text-red-400 border-red-500/20 hover:bg-red-500/20 text-[10px]">
                          <Zap className="w-3 h-3 mr-1" /> Death Cross
                        </Badge>
                      )}
                      {!indicators.golden_cross && !indicators.death_cross && (
                        <span className="text-muted-foreground text-[11px]">No crossover detected</span>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="grid grid-cols-2 gap-3 mt-2">
                    <Skeleton className="h-14" />
                    <Skeleton className="h-14" />
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>

        {/* ── Support/Resistance + Volume Row ── */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Support / Resistance */}
          <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
            <CardHeader className="pb-2 pt-4 px-4">
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-muted-foreground" />
                <CardDescription className="text-[11px] uppercase tracking-wider">Support / Resistance</CardDescription>
              </div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              {sr ? (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between p-2 rounded-lg bg-red-500/5 border border-red-500/10">
                    <span className="text-xs text-red-400">Resistance</span>
                    <span className="font-mono font-bold text-sm">{"\u20B9"}{sr.resistance.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between p-2 rounded-lg bg-muted/30">
                    <span className="text-xs text-muted-foreground">Pivot</span>
                    <span className="font-mono font-medium text-sm">{"\u20B9"}{sr.pivot.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between p-2 rounded-lg bg-emerald-500/5 border border-emerald-500/10">
                    <span className="text-xs text-emerald-400">Support</span>
                    <span className="font-mono font-bold text-sm">{"\u20B9"}{sr.support.toLocaleString()}</span>
                  </div>
                </div>
              ) : (
                <div className="space-y-2"><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /></div>
              )}
            </CardContent>
          </Card>

          {/* Volume Analysis */}
          <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
            <CardHeader className="pb-2 pt-4 px-4">
              <div className="flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-muted-foreground" />
                <CardDescription className="text-[11px] uppercase tracking-wider">Volume Analysis</CardDescription>
              </div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              {vol ? (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <span className="text-[10px] text-muted-foreground">Current Volume</span>
                      <div className="text-base font-bold font-mono">{(vol.current_volume / 1000).toFixed(1)}K</div>
                    </div>
                    <div>
                      <span className="text-[10px] text-muted-foreground">Average Volume</span>
                      <div className="text-base font-bold font-mono text-muted-foreground">{(vol.avg_volume / 1000).toFixed(1)}K</div>
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] mb-1">
                      <span>Spike Ratio</span>
                      <span className={`font-mono font-bold ${vol.spike_ratio >= 1.5 ? "text-amber-400" : "text-muted-foreground"}`}>
                        {vol.spike_ratio}x
                      </span>
                    </div>
                    <Progress
                      value={Math.min((vol.spike_ratio / 3) * 100, 100)}
                      className={`h-2 ${vol.spike_ratio >= 1.5 ? "[&>div]:bg-amber-500" : ""}`}
                    />
                  </div>
                  {vol.is_spike && (
                    <Badge className="bg-amber-500/15 text-amber-400 border-amber-500/20 text-[10px]">
                      <Zap className="w-3 h-3 mr-1" /> Volume Spike Detected
                    </Badge>
                  )}
                </div>
              ) : (
                <div className="space-y-3"><Skeleton className="h-10" /><Skeleton className="h-8" /></div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* ── Chart ── */}
        <TradingChart candles={candles as CandleData[]} signals={chartSignals} height={420} />

        {/* ── Signal History ── */}
        <Card className="border-border/60">
          <CardHeader className="pb-2 pt-4 px-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="w-4 h-4 text-muted-foreground" />
                <CardDescription className="text-[11px] uppercase tracking-wider">Signal History</CardDescription>
              </div>
              <Badge variant="secondary" className="text-[10px]">
                {history?.total ?? 0} signals
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            {loading && !history ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <Skeleton key={i} className="h-16 w-full" />
                ))}
              </div>
            ) : (
              <SignalHistoryList signals={history?.signals ?? []} />
            )}
          </CardContent>
        </Card>

        {/* ── System Status ── */}
        <Card className="border-border/60 bg-gradient-to-br from-card to-muted/20">
          <CardHeader className="pb-2 pt-4 px-4">
            <div className="flex items-center gap-2">
              <Gauge className="w-4 h-4 text-muted-foreground" />
              <CardDescription className="text-[11px] uppercase tracking-wider">System Status</CardDescription>
            </div>
          </CardHeader>
          <CardContent className="px-4 pb-4">
            {status ? (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div>
                  <span className="text-[10px] text-muted-foreground">Status</span>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    <PulseDot color="bg-emerald-500" />
                    <span className="text-sm font-medium text-emerald-400 capitalize">{status.status}</span>
                  </div>
                </div>
                <div>
                  <span className="text-[10px] text-muted-foreground">Uptime</span>
                  <div className="text-sm font-mono font-medium">{status.uptime}</div>
                </div>
                <div>
                  <span className="text-[10px] text-muted-foreground">Analysis Cycles</span>
                  <div className="text-sm font-mono font-medium">{status.analysis_count}</div>
                </div>
                <div>
                  <span className="text-[10px] text-muted-foreground">Last Analysis</span>
                  <div className="text-sm font-mono font-medium">{status.last_analysis ?? "--"}</div>
                </div>
              </div>
            ) : (
              <Skeleton className="h-12 w-full" />
            )}
          </CardContent>
        </Card>
      </main>

      {/* ── Footer ── */}
      <footer className="fixed bottom-0 left-0 right-0 border-t border-border bg-background/80 backdrop-blur-md z-50">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 py-2 flex items-center justify-between">
          <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
            <Signal className="w-3.5 h-3.5" />
            <span>Signal Only {"\u2022"} No Auto Trading</span>
          </div>
          <div className="text-[10px] text-muted-foreground">
            v{status?.version ?? "1.0.0"} {"\u2022"} Algo Trading Signal System
          </div>
        </div>
      </footer>
    </div>
  );
}
