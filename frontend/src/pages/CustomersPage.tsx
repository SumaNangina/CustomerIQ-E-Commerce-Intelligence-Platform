import React, { useEffect, useState } from 'react';
import { Download, Search } from 'lucide-react';
import { api } from '../api/client';
import type { DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';

interface CustomersPageProps {
  dataStatus: DataStatusResponse | null;
  initialSearch?: string;
}

export const CustomersPage: React.FC<CustomersPageProps> = ({ dataStatus, initialSearch = '' }) => {
  const [search, setSearch] = useState(initialSearch);
  const [country, setCountry] = useState('all');
  const [segment, setSegment] = useState('all');
  const [riskTier, setRiskTier] = useState('all');
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSearch(initialSearch);
    setOffset(0);
  }, [initialSearch]);

  const load = async (nextOffset = offset) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getCustomers({ search, country, segment, risk_tier: riskTier, limit: 30, offset: nextOffset });
      setRows(res.customers);
      setTotal(res.total);
      setOffset(res.offset);
    } catch (e: any) {
      setError(e.message || 'Failed to load customers.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(0);
  }, [search, country, segment, riskTier, dataStatus?.metadata?.id]);

  const countries = dataStatus?.filter_options?.countries ?? [];
  const riskVariant = (tier: string) => {
    if (tier.includes('Elevated')) return 'rose';
    if (tier.includes('Moderate')) return 'amber';
    return 'emerald';
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[#232329] bg-[#111114] p-3.5">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by CustomerID, Country, or Segment..."
            className="h-8 w-full rounded-lg border border-[#232329] bg-[#09090b] pl-8 pr-3 text-xs text-zinc-200 outline-none focus:border-indigo-500"
          />
        </div>

        <select
          value={country}
          onChange={(e) => setCountry(e.target.value)}
          className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
        >
          <option value="all">All Countries</option>
          {countries.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        <select
          value={segment}
          onChange={(e) => setSegment(e.target.value)}
          className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
        >
          <option value="all">All Segments</option>
          {['Champions', 'Loyal Customers', 'Potential Loyalists', 'New Customers', 'At Risk', 'Cannot Lose Them', 'Hibernating Customers'].map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <select
          value={riskTier}
          onChange={(e) => setRiskTier(e.target.value)}
          className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
        >
          <option value="all">All Churn Risk Tiers</option>
          <option value="Elevated Risk (High)">Elevated Risk (High)</option>
          <option value="Moderate Risk">Moderate Risk</option>
          <option value="Low Risk">Low Risk</option>
        </select>

        <a
          href={api.exportUrls.customers({ search, country, segment, risk_tier: riskTier })}
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 hover:border-indigo-500/40"
        >
          <Download className="h-3.5 w-3.5 text-indigo-400" />
          Export Filtered CSV
        </a>
      </div>

      {loading && <LoadingState label="Loading unified customer intelligence records..." />}
      {error && <ErrorState message={error} onRetry={() => load(offset)} />}

      {!loading && !error && (
        <Card
          title="Unified Customer Directory"
          subtitle={`${total.toLocaleString()} matching customers sorted by cumulative spend`}
          action={
            <div className="flex items-center gap-2 text-xs">
              <button
                disabled={offset === 0}
                onClick={() => load(Math.max(0, offset - 30))}
                className="rounded-md border border-[#2e2e36] bg-[#18181c] px-2.5 py-1 text-zinc-300 disabled:opacity-40"
              >
                Prev
              </button>
              <span className="font-mono text-zinc-400">
                {total === 0 ? 0 : offset + 1}-{Math.min(offset + 30, total)} / {total}
              </span>
              <button
                disabled={offset + 30 >= total}
                onClick={() => load(offset + 30)}
                className="rounded-md border border-[#2e2e36] bg-[#18181c] px-2.5 py-1 text-zinc-300 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          }
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                  <th className="pb-2">Customer</th>
                  <th className="pb-2">Country</th>
                  <th className="pb-2">RFM Segment</th>
                  <th className="pb-2 text-right">Recency</th>
                  <th className="pb-2 text-right">Freq</th>
                  <th className="pb-2 text-right">Historical</th>
                  <th className="pb-2 text-right">Pred CLV (12m)</th>
                  <th className="pb-2 text-right">P(Alive)</th>
                  <th className="pb-2 text-right">Churn Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e1e24]">
                {rows.map((c) => (
                  <tr key={c.customer_id} className="hover:bg-white/[0.02]">
                    <td className="py-2.5 font-mono font-medium text-indigo-300">{c.customer_id}</td>
                    <td className="py-2.5 text-zinc-300">{c.country}</td>
                    <td className="py-2.5"><Badge variant="indigo">{c.segment}</Badge></td>
                    <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{c.recency_days}d</td>
                    <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{c.frequency}</td>
                    <td className="py-2.5 text-right font-mono text-zinc-100 tabular-nums">${c.historical_clv.toLocaleString()}</td>
                    <td className="py-2.5 text-right font-mono text-cyan-300 tabular-nums">${c.predicted_clv_12m.toLocaleString()}</td>
                    <td className="py-2.5 text-right font-mono text-zinc-400 tabular-nums">{(c.p_alive * 100).toFixed(0)}%</td>
                    <td className="py-2.5 text-right">
                      <Badge variant={riskVariant(c.risk_tier)}>
                        {c.churn_risk_probability !== null ? `${(c.churn_risk_probability * 100).toFixed(1)}%` : 'N/A'}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};
