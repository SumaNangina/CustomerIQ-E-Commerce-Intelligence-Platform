import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  ZAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Download, SlidersHorizontal } from 'lucide-react';
import { api } from '../api/client';
import type { RfmResponse, DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';
import { CustomTooltip } from '../components/charts/CustomTooltip';

const PALETTE = ['#6366f1', '#22d3ee', '#10b981', '#f59e0b', '#f43f5e', '#a855f7', '#64748b'];

export const SegmentationPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [nClusters, setNClusters] = useState<number | undefined>(undefined);
  const [data, setData] = useState<RfmResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (k?: number) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getRfm(k);
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to run RFM segmentation.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(nClusters);
  }, [nClusters, dataStatus?.metadata?.id]);

  if (loading) return <LoadingState label="Standardizing RFM features and fitting K-Means clusters..." />;
  if (error || !data) return <ErrorState message={error || 'No RFM data'} onRetry={() => load(nClusters)} />;

  // Group scatter points by segment for legend clarity
  const groupedScatter = data.segments.map((seg, idx) => ({
    name: seg.segment,
    color: PALETTE[idx % PALETTE.length],
    points: data.scatter_points.filter((p) => p.segment === seg.segment),
  }));

  return (
    <div className="space-y-5">
      {/* Control Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#232329] bg-[#111114] p-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-zinc-200">K-Means Cluster Configuration</span>
            <Badge variant="indigo">Chosen K = {data.chosen_k}</Badge>
            <Badge variant="emerald">Silhouette = {data.silhouette_score.toFixed(3)}</Badge>
            <Badge variant="neutral">Auto-Recommended K = {data.recommended_k}</Badge>
          </div>
          <p className="max-w-3xl text-xs text-zinc-400">{data.methodology}</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-3.5 w-3.5 text-zinc-400" />
            <label className="text-xs text-zinc-400">Clusters (K):</label>
            <select
              value={nClusters ?? ''}
              onChange={(e) => setNClusters(e.target.value ? Number(e.target.value) : undefined)}
              className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
            >
              <option value="">Auto ({data.recommended_k})</option>
              {[3, 4, 5, 6, 7].map((k) => (
                <option key={k} value={k}>K = {k}</option>
              ))}
            </select>
          </div>

          <a
            href={api.exportUrls.rfm(data.chosen_k)}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 hover:border-indigo-500/40"
          >
            <Download className="h-3.5 w-3.5 text-indigo-400" />
            Export Segments CSV
          </a>
        </div>
      </div>

      {/* Elbow + Silhouette & Revenue Contribution */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card
          className="lg:col-span-6"
          title="Elbow Method & Silhouette Score Validation"
          subtitle="Evaluating inertia (within-cluster SSE) and cluster separation across K = 2..8"
        >
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.elbow_curve}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="k" stroke="#71717a" fontSize={11} tickFormatter={(k) => `K=${k}`} />
                <YAxis yAxisId="left" stroke="#6366f1" fontSize={11} />
                <YAxis yAxisId="right" orientation="right" stroke="#22d3ee" fontSize={11} domain={[0, 1]} />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line yAxisId="left" type="monotone" dataKey="inertia" name="Inertia (SSE)" stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} />
                <Line yAxisId="right" type="monotone" dataKey="silhouette_score" name="Silhouette Score" stroke="#22d3ee" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card
          className="lg:col-span-6"
          title="Segment Customer Count vs Revenue Share"
          subtitle="Percentage of customers compared with revenue contribution per segment"
        >
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.segments}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="segment" stroke="#71717a" fontSize={10} interval={0} angle={-12} textAnchor="end" height={45} />
                <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `${v}%`} />
                <Tooltip content={<CustomTooltip valueFormatter={(v) => `${v}%`} />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="customer_share_pct" name="Customer Share %" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                <Bar dataKey="revenue_share_pct" name="Revenue Share %" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* RFM Scatter Plot */}
      <Card
        title="RFM Cluster Visualization (Recency vs Monetary Spend)"
        subtitle="Each point represents an individual customer; bubble size reflects order Frequency"
      >
        <div className="h-[310px]">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 10 }}>
              <CartesianGrid stroke="#232329" strokeDasharray="3 3" />
              <XAxis type="number" dataKey="recency" name="Recency (days)" stroke="#71717a" fontSize={11} unit="d" />
              <YAxis type="number" dataKey="monetary" name="Monetary ($)" stroke="#71717a" fontSize={11} tickFormatter={(v) => `$${v}`} />
              <ZAxis type="number" dataKey="frequency" range={[24, 220]} name="Frequency" />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const pt = payload[0].payload;
                  return (
                    <div className="rounded-lg border border-[#2e2e36] bg-[#18181c] p-2.5 text-xs shadow-xl">
                      <div className="font-semibold text-zinc-100">{pt.segment}</div>
                      <div className="font-mono text-[11px] text-indigo-300">Customer {pt.customer_id} · {pt.country}</div>
                      <div className="mt-1 space-y-0.5 text-zinc-300 tabular-nums">
                        <div>Recency: {pt.recency} days</div>
                        <div>Frequency: {pt.frequency} orders</div>
                        <div>Monetary: ${pt.monetary.toLocaleString()}</div>
                      </div>
                    </div>
                  );
                }}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {groupedScatter.map((grp) => (
                <Scatter key={grp.name} name={grp.name} data={grp.points} fill={grp.color} fillOpacity={0.72} />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* Segment Characteristics Table */}
      <Card
        title="Data-Derived RFM Segment Profiles"
        subtitle={`Global customer medians: Recency ${data.global_medians.recency}d · Frequency ${data.global_medians.frequency} · Monetary $${data.global_medians.monetary.toLocaleString()}`}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                <th className="pb-2">Segment</th>
                <th className="pb-2 text-right">Customers</th>
                <th className="pb-2 text-right">Revenue</th>
                <th className="pb-2 text-right">Rev Share</th>
                <th className="pb-2 text-right">Avg Recency</th>
                <th className="pb-2 text-right">Avg Freq</th>
                <th className="pb-2 text-right">Avg Spend</th>
                <th className="pb-2 pl-4">Centroid Rationale</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e1e24]">
              {data.segments.map((seg, idx) => (
                <tr key={seg.cluster_id} className="hover:bg-white/[0.02]">
                  <td className="py-3 pr-3 font-medium text-zinc-100">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: PALETTE[idx % PALETTE.length] }}
                      />
                      <span>{seg.segment}</span>
                    </div>
                  </td>
                  <td className="py-3 text-right font-mono text-zinc-300 tabular-nums">
                    {seg.customer_count.toLocaleString()} ({seg.customer_share_pct}%)
                  </td>
                  <td className="py-3 text-right font-mono text-zinc-100 tabular-nums">
                    ${seg.total_revenue.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                  </td>
                  <td className="py-3 text-right font-mono text-indigo-300 tabular-nums">{seg.revenue_share_pct}%</td>
                  <td className="py-3 text-right font-mono text-zinc-300 tabular-nums">{seg.avg_recency}d</td>
                  <td className="py-3 text-right font-mono text-zinc-300 tabular-nums">{seg.avg_frequency}</td>
                  <td className="py-3 text-right font-mono text-emerald-300 tabular-nums">${seg.avg_monetary.toLocaleString()}</td>
                  <td className="max-w-sm py-3 pl-4 text-zinc-400">{seg.rationale}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
