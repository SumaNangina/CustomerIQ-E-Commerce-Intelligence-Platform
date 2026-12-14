import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Download, DollarSign, TrendingUp, PieChart as PieIcon, Clock } from 'lucide-react';
import { api } from '../api/client';
import type { ClvResponse, DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { KpiCard } from '../components/ui/KpiCard';
import { Badge } from '../components/ui/Badge';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';
import { CustomTooltip } from '../components/charts/CustomTooltip';

export const ClvPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [horizon, setHorizon] = useState(12);
  const [data, setData] = useState<ClvResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (h = horizon) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getClv(h);
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to calculate CLV.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(horizon);
  }, [horizon, dataStatus?.metadata?.id]);

  if (loading) return <LoadingState label="Computing Historical & Empirical-Bayes Predicted CLV..." />;
  if (error || !data) return <ErrorState message={error || 'No CLV data'} onRetry={() => load(horizon)} />;

  const s = data.summary;

  return (
    <div className="space-y-5">
      {/* Methodology & Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#232329] bg-[#111114] p-4">
        <p className="max-w-3xl text-xs text-zinc-400">
          <strong className="text-zinc-200">CLV Methodology: </strong>
          {data.methodology}
        </p>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-zinc-400">Horizon:</span>
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
            >
              <option value={6}>6 Months</option>
              <option value={12}>12 Months</option>
              <option value={24}>24 Months</option>
            </select>
          </div>
          <a
            href={api.exportUrls.clv(horizon)}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 hover:border-indigo-500/40"
          >
            <Download className="h-3.5 w-3.5 text-indigo-400" />
            Export CLV CSV
          </a>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Historical Realized CLV"
          value={`$${s.avg_historical_clv.toLocaleString()}`}
          sublabel={`Total realized: $${s.total_historical_clv.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
          icon={DollarSign}
          tone="indigo"
        />
        <KpiCard
          label={`Predicted CLV (${horizon}m)`}
          value={`$${s.avg_predicted_clv_12m.toLocaleString()}`}
          sublabel={`Total future pool: $${s.total_predicted_clv_12m.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
          icon={TrendingUp}
          tone="cyan"
        />
        <KpiCard
          label="Top 20% Concentration"
          value={`${s.top_20_pct_historical_share}%`}
          sublabel={`${s.top_20_pct_predicted_share}% of predicted future CLV`}
          icon={PieIcon}
          tone="amber"
        />
        <KpiCard
          label="Avg Purchase Lifespan"
          value={`${s.avg_lifespan_days} days`}
          sublabel={`Avg Freq: ${s.avg_purchase_frequency} · Global AOV: $${s.global_aov}`}
          icon={Clock}
          tone="emerald"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card
          className="lg:col-span-6"
          title={`Predicted ${horizon}-Month CLV Distribution`}
          subtitle="Customer count across forward expected value tiers"
        >
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.distribution}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="bucket" stroke="#71717a" fontSize={10} interval={0} angle={-18} textAnchor="end" height={50} />
                <YAxis stroke="#71717a" fontSize={11} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="customer_count" name="Customers" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card
          className="lg:col-span-6"
          title="Revenue Concentration (Pareto Curve)"
          subtitle="Cumulative revenue & predicted CLV held by top X% of customers"
        >
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.pareto_concentration}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="top_pct_customers" stroke="#71717a" fontSize={11} tickFormatter={(v) => `Top ${v}%`} />
                <YAxis stroke="#71717a" fontSize={11} domain={[0, 100]} tickFormatter={(v) => `${v}%`} />
                <Tooltip content={<CustomTooltip valueFormatter={(v) => `${v}%`} />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="historical_revenue_share_pct" name="Historical Revenue %" stroke="#6366f1" strokeWidth={2} />
                <Line type="monotone" dataKey="predicted_clv_share_pct" name="Predicted CLV %" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* CLV by Segment */}
      <Card
        title="Historical vs Predicted CLV by RFM Segment"
        subtitle="Distinguishing past realized spend from forward retention-adjusted estimated value"
      >
        <div className="h-[270px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.clv_by_segment}>
              <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="segment" stroke="#71717a" fontSize={11} />
              <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `$${v}`} />
              <Tooltip content={<CustomTooltip valueFormatter={(v) => `$${v.toLocaleString()}`} />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="avg_historical_clv" name="Avg Historical CLV ($)" fill="#6366f1" radius={[4, 4, 0, 0]} />
              <Bar dataKey="avg_predicted_clv" name={`Avg Predicted ${horizon}m CLV ($)`} fill="#22d3ee" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* Top High-Value Customers */}
      <Card
        title="Top High-Value Customers"
        subtitle="Ranked by total estimated CLV (Historical Spend + Predicted Future Value)"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                <th className="pb-2">Customer</th>
                <th className="pb-2">Country</th>
                <th className="pb-2">Segment</th>
                <th className="pb-2 text-right">Freq</th>
                <th className="pb-2 text-right">AOV</th>
                <th className="pb-2 text-right">Lifespan</th>
                <th className="pb-2 text-right">P(Alive)</th>
                <th className="pb-2 text-right">Historical CLV</th>
                <th className="pb-2 text-right">Predicted ({horizon}m)</th>
                <th className="pb-2 text-right">Total Est. CLV</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e1e24]">
              {data.top_customers.slice(0, 30).map((c) => (
                <tr key={c.customer_id} className="hover:bg-white/[0.02]">
                  <td className="py-2 font-mono font-medium text-indigo-300">{c.customer_id}</td>
                  <td className="py-2 text-zinc-300">{c.country}</td>
                  <td className="py-2"><Badge variant="indigo">{c.segment}</Badge></td>
                  <td className="py-2 text-right font-mono text-zinc-300 tabular-nums">{c.frequency}</td>
                  <td className="py-2 text-right font-mono text-zinc-300 tabular-nums">${c.aov.toLocaleString()}</td>
                  <td className="py-2 text-right font-mono text-zinc-400 tabular-nums">{c.lifespan_days}d</td>
                  <td className="py-2 text-right font-mono text-emerald-300 tabular-nums">{(c.p_alive * 100).toFixed(0)}%</td>
                  <td className="py-2 text-right font-mono text-zinc-200 tabular-nums">${c.historical_clv.toLocaleString()}</td>
                  <td className="py-2 text-right font-mono text-cyan-300 tabular-nums">${c.predicted_clv_12m.toLocaleString()}</td>
                  <td className="py-2 text-right font-mono font-semibold text-zinc-50 tabular-nums">${c.total_estimated_clv.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
