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
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import {
  DollarSign,
  ShoppingBag,
  Users,
  Receipt,
  Repeat,
  Gem,
  Filter,
  RotateCcw,
} from 'lucide-react';
import { api } from '../api/client';
import type { OverviewResponse, DataStatusResponse } from '../types/analytics';
import { KpiCard } from '../components/ui/KpiCard';
import { Card } from '../components/ui/Card';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';
import { CustomTooltip } from '../components/charts/CustomTooltip';

const SEGMENT_COLORS = ['#6366f1', '#22d3ee', '#10b981', '#f59e0b', '#f43f5e', '#a855f7', '#64748b'];

interface OverviewPageProps {
  dataStatus: DataStatusResponse | null;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({ dataStatus }) => {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [country, setCountry] = useState('all');
  const [product, setProduct] = useState('all');
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getOverview({ start_date: startDate, end_date: endDate, country, product });
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to load executive overview.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [startDate, endDate, country, product, dataStatus?.metadata?.id]);

  const resetFilters = () => {
    setStartDate('');
    setEndDate('');
    setCountry('all');
    setProduct('all');
  };

  const countries = dataStatus?.filter_options?.countries ?? [];
  const products = dataStatus?.filter_options?.products ?? [];
  const minDate = dataStatus?.filter_options?.min_date ?? '';
  const maxDate = dataStatus?.filter_options?.max_date ?? '';

  return (
    <div className="space-y-5">
      {/* Interactive Filter Bar */}
      <div className="flex flex-wrap items-end gap-3 rounded-xl border border-[#232329] bg-[#111114] p-3.5">
        <div className="flex items-center gap-1.5 self-center pr-2 text-xs font-medium text-zinc-400">
          <Filter className="h-3.5 w-3.5 text-indigo-400" />
          <span>Filters</span>
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[10px] font-medium uppercase tracking-wider text-zinc-500">From</label>
          <input
            type="date"
            value={startDate}
            min={minDate}
            max={maxDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200 outline-none focus:border-indigo-500"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[10px] font-medium uppercase tracking-wider text-zinc-500">To</label>
          <input
            type="date"
            value={endDate}
            min={minDate}
            max={maxDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200 outline-none focus:border-indigo-500"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[10px] font-medium uppercase tracking-wider text-zinc-500">Country</label>
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="h-8 min-w-[150px] rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200 outline-none focus:border-indigo-500"
          >
            <option value="all">All Countries</option>
            {countries.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[10px] font-medium uppercase tracking-wider text-zinc-500">Product</label>
          <select
            value={product}
            onChange={(e) => setProduct(e.target.value)}
            className="h-8 max-w-[240px] rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200 outline-none focus:border-indigo-500"
          >
            <option value="all">All Products</option>
            {products.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={resetFilters}
          className="ml-auto inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs text-zinc-300 transition hover:bg-zinc-800"
        >
          <RotateCcw className="h-3 w-3" />
          Reset
        </button>
      </div>

      {loading && <LoadingState label="Computing KPIs and transaction trends..." />}
      {error && <ErrorState message={error} onRetry={load} />}

      {!loading && !error && data && (
        <>
          {data.empty ? (
            <Card title="No Matching Transactions">
              <p className="text-sm text-zinc-400">
                No transactions match the selected date, country, and product filters. Reset filters to view full dataset metrics.
              </p>
            </Card>
          ) : (
            <>
              {/* 6 KPI Cards */}
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
                <KpiCard
                  label="Total Revenue"
                  value={`$${data.kpis.total_revenue.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
                  sublabel="Net valid completed spend"
                  icon={DollarSign}
                  tone="indigo"
                />
                <KpiCard
                  label="Total Orders"
                  value={data.kpis.total_orders.toLocaleString()}
                  sublabel="Distinct valid invoices"
                  icon={ShoppingBag}
                  tone="cyan"
                />
                <KpiCard
                  label="Unique Customers"
                  value={data.kpis.unique_customers.toLocaleString()}
                  sublabel="Identified CustomerIDs"
                  icon={Users}
                  tone="emerald"
                />
                <KpiCard
                  label="Average Order Value"
                  value={`$${data.kpis.average_order_value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
                  sublabel="Revenue / distinct order"
                  icon={Receipt}
                  tone="amber"
                />
                <KpiCard
                  label="Repeat Retention"
                  value={`${data.kpis.retention_rate_pct}%`}
                  sublabel="Customers with >= 2 orders"
                  icon={Repeat}
                  tone="cyan"
                />
                <KpiCard
                  label="Est. Customer LTV"
                  value={`$${data.kpis.estimated_clv.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
                  sublabel="Historical + 12m predicted"
                  icon={Gem}
                  tone="indigo"
                />
              </div>

              {/* Row 1: Monthly Revenue + New vs Returning */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <Card
                  className="lg:col-span-7"
                  title="Monthly Revenue Trend"
                  subtitle="Cumulative transaction revenue per calendar month"
                >
                  <div className="h-[280px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.monthly_revenue}>
                        <defs>
                          <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#6366f1" stopOpacity={0.32} />
                            <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="month" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis
                          stroke="#71717a"
                          fontSize={11}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                        />
                        <Tooltip
                          content={
                            <CustomTooltip
                              valueFormatter={(v, name) =>
                                name.toLowerCase().includes('revenue')
                                  ? `$${v.toLocaleString(undefined, { maximumFractionDigits: 2 })}`
                                  : v.toLocaleString()
                              }
                            />
                          }
                        />
                        <Area
                          type="monotone"
                          dataKey="revenue"
                          name="Revenue"
                          stroke="#6366f1"
                          strokeWidth={2}
                          fill="url(#revGrad)"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card
                  className="lg:col-span-5"
                  title="New vs Returning Customers"
                  subtitle="Monthly active customer composition by acquisition status"
                >
                  <div className="h-[280px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.new_vs_returning}>
                        <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="month" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <Tooltip content={<CustomTooltip />} />
                        <Bar dataKey="returning_customers" name="Returning" stackId="a" fill="#6366f1" radius={[0, 0, 0, 0]} />
                        <Bar dataKey="new_customers" name="New" stackId="a" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </div>

              {/* Row 2: Daily Patterns + Purchase Frequency + Segment Revenue */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <Card
                  className="lg:col-span-4"
                  title="Weekly Purchasing Pattern"
                  subtitle="Revenue distribution across days of the week"
                >
                  <div className="h-[240px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.daily_patterns}>
                        <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="day" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                        <Tooltip
                          content={
                            <CustomTooltip
                              valueFormatter={(v, name) =>
                                name === 'Revenue' ? `$${v.toLocaleString()}` : v.toLocaleString()
                              }
                            />
                          }
                        />
                        <Bar dataKey="revenue" name="Revenue" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card
                  className="lg:col-span-4"
                  title="Customer Purchase Frequency"
                  subtitle="Distribution of order counts per customer"
                >
                  <div className="h-[240px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.purchase_frequency_distribution}>
                        <CartesianGrid stroke="#232329" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="bucket" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                        <Tooltip content={<CustomTooltip />} />
                        <Bar dataKey="customers" name="Customers" fill="#10b981" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card
                  className="lg:col-span-4"
                  title="Revenue by RFM Segment"
                  subtitle="Share of filtered revenue across K-Means segments"
                >
                  <div className="flex h-[240px] items-center gap-3">
                    <div className="h-full w-1/2">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={data.revenue_by_segment}
                            dataKey="revenue"
                            nameKey="segment"
                            innerRadius={45}
                            outerRadius={76}
                            paddingAngle={2}
                          >
                            {data.revenue_by_segment.map((_, idx) => (
                              <Cell key={idx} fill={SEGMENT_COLORS[idx % SEGMENT_COLORS.length]} />
                            ))}
                          </Pie>
                          <Tooltip
                            content={
                              <CustomTooltip
                                valueFormatter={(v) => `$${v.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
                              />
                            }
                          />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="w-1/2 space-y-1.5 overflow-y-auto pr-1 text-xs">
                      {data.revenue_by_segment.map((seg, idx) => (
                        <div key={seg.segment} className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-1.5 truncate">
                            <span
                              className="h-2 w-2 shrink-0 rounded-full"
                              style={{ backgroundColor: SEGMENT_COLORS[idx % SEGMENT_COLORS.length] }}
                            />
                            <span className="truncate text-zinc-300">{seg.segment}</span>
                          </div>
                          <span className="font-mono text-zinc-400 tabular-nums">{seg.share_pct}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              </div>

              {/* Row 3: Top Products + Revenue by Country */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <Card
                  className="lg:col-span-6"
                  title="Top-Performing Products"
                  subtitle="Highest revenue SKUs in active selection"
                >
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                          <th className="pb-2">Product</th>
                          <th className="pb-2 text-right">Units</th>
                          <th className="pb-2 text-right">Orders</th>
                          <th className="pb-2 text-right">Revenue</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#1e1e24]">
                        {data.top_products.map((p) => (
                          <tr key={p.stock_code + p.description} className="hover:bg-white/[0.02]">
                            <td className="py-2 pr-3">
                              <div className="max-w-[260px] truncate font-medium text-zinc-200">{p.description}</div>
                              <div className="font-mono text-[10px] text-zinc-500">{p.stock_code}</div>
                            </td>
                            <td className="py-2 text-right font-mono text-zinc-300 tabular-nums">{p.units_sold.toLocaleString()}</td>
                            <td className="py-2 text-right font-mono text-zinc-400 tabular-nums">{p.orders.toLocaleString()}</td>
                            <td className="py-2 text-right font-mono font-medium text-zinc-100 tabular-nums">
                              ${p.revenue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>

                <Card
                  className="lg:col-span-6"
                  title="Revenue by Country"
                  subtitle="Geographic breakdown of completed revenue and customers"
                >
                  <div className="h-[290px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.revenue_by_country.slice(0, 8)} layout="vertical" margin={{ left: 10 }}>
                        <CartesianGrid stroke="#232329" strokeDasharray="3 3" horizontal={false} />
                        <XAxis
                          type="number"
                          stroke="#71717a"
                          fontSize={11}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                        />
                        <YAxis
                          type="category"
                          dataKey="country"
                          stroke="#a1a1aa"
                          fontSize={11}
                          width={110}
                          tickLine={false}
                          axisLine={false}
                        />
                        <Tooltip
                          content={
                            <CustomTooltip
                              valueFormatter={(v) => `$${v.toLocaleString(undefined, { maximumFractionDigits: 2 })}`}
                            />
                          }
                        />
                        <Bar dataKey="revenue" name="Revenue" fill="#6366f1" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
};
