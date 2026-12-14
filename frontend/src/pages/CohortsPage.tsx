import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Download, Users, Repeat, TrendingDown } from 'lucide-react';
import { api } from '../api/client';
import type { CohortResponse, DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { KpiCard } from '../components/ui/KpiCard';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';
import { CustomTooltip } from '../components/charts/CustomTooltip';

function cellColor(val: number | null, offset: number): string {
  if (val === null) return 'bg-transparent text-zinc-600';
  if (offset === 0) return 'bg-indigo-500/25 text-indigo-200 border border-indigo-500/30';
  if (val >= 45) return 'bg-emerald-500/35 text-emerald-100';
  if (val >= 30) return 'bg-indigo-500/35 text-indigo-100';
  if (val >= 20) return 'bg-indigo-500/20 text-indigo-200';
  if (val >= 10) return 'bg-cyan-500/15 text-cyan-200';
  if (val > 0) return 'bg-zinc-800/80 text-zinc-300';
  return 'bg-zinc-900/50 text-zinc-600';
}

export const CohortsPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [data, setData] = useState<CohortResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getCohorts();
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to compute cohort retention.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [dataStatus?.metadata?.id]);

  if (loading) return <LoadingState label="Computing monthly acquisition cohorts and retention matrix..." />;
  if (error || !data) return <ErrorState message={error || 'No cohort data'} onRetry={load} />;

  const monthKeys = Array.from({ length: data.max_month_offset + 1 }, (_, i) => `M${i}`);

  return (
    <div className="space-y-5">
      {/* Methodology & Export */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#232329] bg-[#111114] p-4">
        <p className="max-w-3xl text-xs text-zinc-400">
          <strong className="text-zinc-200">Retention Methodology: </strong>
          {data.methodology}
        </p>
        <a
          href={api.exportUrls.cohorts()}
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 hover:border-indigo-500/40"
        >
          <Download className="h-3.5 w-3.5 text-indigo-400" />
          Export Cohort CSV
        </a>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Acquisition Cohorts" value={String(data.total_cohorts)} sublabel="Distinct first-purchase months" icon={Users} tone="indigo" />
        <KpiCard label="Repeat Purchase Rate" value={`${data.overall_repeat_purchase_rate_pct}%`} sublabel="Customers with >= 2 orders" icon={Repeat} tone="emerald" />
        <KpiCard label="Avg M+1 Retention" value={`${data.m1_avg_retention_pct}%`} sublabel="Mean retention one month post-acquisition" icon={Users} tone="cyan" />
        <KpiCard
          label="Largest Drop-Off"
          value={data.largest_drop_off ? `${data.largest_drop_off.transition}` : 'N/A'}
          sublabel={data.largest_drop_off ? `-${data.largest_drop_off.drop_pct_points} pp retention decline` : ''}
          icon={TrendingDown}
          tone="rose"
        />
      </div>

      {/* Period Comparison Banner */}
      {data.period_comparison && (
        <div className="rounded-xl border border-[#232329] bg-[#111114] p-4 text-xs text-zinc-300">
          <span className="font-semibold text-zinc-100">Period-over-Period Retention Comparison: </span>
          Early cohorts ({data.period_comparison.early_cohorts_range}) averaged{' '}
          <span className="font-mono font-semibold text-cyan-300">{data.period_comparison.early_m1_retention_pct}%</span> M+1 retention vs{' '}
          <span className="font-mono font-semibold text-indigo-300">{data.period_comparison.recent_m1_retention_pct}%</span> for recent cohorts (
          {data.period_comparison.recent_cohorts_range}) — a{' '}
          <span className={data.period_comparison.delta_pct_points >= 0 ? 'font-mono text-emerald-400' : 'font-mono text-rose-400'}>
            {data.period_comparison.delta_pct_points >= 0 ? '+' : ''}
            {data.period_comparison.delta_pct_points} percentage points
          </span>{' '}
          difference.
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card
          className="lg:col-span-7"
          title="Average Retention Decay Curve"
          subtitle="Mean active customer retention across cohort month offsets (M0..Mn)"
        >
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.avg_retention_curve}>
                <defs>
                  <linearGradient id="retGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" stroke="#71717a" fontSize={11} />
                <YAxis stroke="#71717a" fontSize={11} domain={[0, 100]} tickFormatter={(v) => `${v}%`} />
                <Tooltip content={<CustomTooltip valueFormatter={(v, n) => (n.includes('Retention') ? `${v}%` : String(v))} />} />
                <Area type="monotone" dataKey="avg_retention_pct" name="Avg Retention" stroke="#22d3ee" strokeWidth={2} fill="url(#retGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card
          className="lg:col-span-5"
          title="Month-to-Month Drop-Off Magnitude"
          subtitle="Percentage-point loss between consecutive retention intervals"
        >
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.drop_offs.slice(0, 8)}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="transition" stroke="#71717a" fontSize={10} />
                <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `${v}pp`} />
                <Tooltip content={<CustomTooltip valueFormatter={(v) => `${v} pp`} />} />
                <Bar dataKey="drop_pct_points" name="Retention Drop" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Cohort Retention Heatmap */}
      <Card
        title="Monthly Cohort Retention Heatmap"
        subtitle="Percentage of each acquisition cohort remaining active in subsequent calendar months"
      >
        <div className="overflow-x-auto">
          <table className="w-full border-separate border-spacing-1 text-center text-[11px]">
            <thead>
              <tr className="text-zinc-500">
                <th className="px-2 py-1 text-left font-medium">Cohort</th>
                <th className="px-2 py-1 text-right font-medium">Size</th>
                <th className="px-2 py-1 text-right font-medium">Repeat %</th>
                {monthKeys.map((mk) => (
                  <th key={mk} className="min-w-[48px] px-1.5 py-1 font-mono font-medium">
                    {mk}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.heatmap.map((row) => (
                <tr key={row.cohort}>
                  <td className="px-2 py-1 text-left font-mono font-medium text-zinc-200">{row.cohort}</td>
                  <td className="px-2 py-1 text-right font-mono text-zinc-400 tabular-nums">{row.cohort_size}</td>
                  <td className="px-2 py-1 text-right font-mono text-emerald-300 tabular-nums">{row.repeat_purchase_rate_pct}%</td>
                  {monthKeys.map((mk, idx) => {
                    const val = row.retention[mk];
                    return (
                      <td
                        key={mk}
                        title={val !== null ? `Cohort ${row.cohort} @ ${mk}: ${val}% active` : 'Unobserved future period'}
                        className={`rounded px-1.5 py-1.5 font-mono tabular-nums ${cellColor(val, idx)}`}
                      >
                        {val !== null ? `${val.toFixed(1)}%` : '—'}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
