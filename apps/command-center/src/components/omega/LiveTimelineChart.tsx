import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HorizonxTimelinePoint } from "../../types/horizonx";

interface LiveTimelineChartProps {
  /** Rolling campus-load timeline from HorizonX (`snapshot.timeline`). */
  timeline: HorizonxTimelinePoint[];
  height?: number;
}

/** Real-time campus load (kW) sparkline — replaces the old mock sparkline. */
export function LiveTimelineChart({ timeline, height = 72 }: LiveTimelineChartProps) {
  const data = timeline.map((p) => ({ ts: p.ts.slice(11) || p.ts, kw: p.kw }));

  if (data.length === 0) {
    return (
      <div className="flex h-16 items-center justify-center text-[10px] text-slate-600">
        En attente du flux campus…
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
        <defs>
          <linearGradient id="kwFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.4} />
            <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="ts" hide />
        <YAxis hide domain={["dataMin - 5", "dataMax + 5"]} />
        <Tooltip
          contentStyle={{
            background: "#0a0a12",
            border: "1px solid rgba(34,211,238,0.3)",
            borderRadius: 4,
            fontSize: 11,
            fontFamily: "ui-monospace, monospace",
          }}
          labelStyle={{ color: "#94a3b8" }}
          formatter={(v) => [`${v} kW`, "Charge"]}
        />
        <Area
          type="monotone"
          dataKey="kw"
          stroke="#22d3ee"
          strokeWidth={1.5}
          fill="url(#kwFill)"
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
