import React, { useEffect, useState } from 'react';
import { CheckCircle2, MinusCircle, TrendingUp, AlertTriangle } from 'lucide-react';
import { api } from '../api/client';
import type { StatsResponse, DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';

function corrBg(val: number): string {
  if (val >= 0.6) return 'bg-indigo-500/40 text-indigo-100';
  if (val >= 0.25) return 'bg-indigo-500/20 text-indigo-200';
  if (val <= -0.5) return 'bg-rose-500/35 text-rose-100';
  if (val <= -0.2) return 'bg-rose-500/15 text-rose-200';
  return 'bg-zinc-900/60 text-zinc-400';
}

export const StatsPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [data, setData] = useState<StatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getStats();
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to run statistical analysis.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [dataStatus?.metadata?.id]);

  if (loading) return <LoadingState label="Checking normality assumptions, running hypothesis tests, and computing 95% CIs..." />;
  if (error || !data) return <ErrorState message={error || 'No stats data'} onRetry={load} />;

  return (
    <div className="space-y-5">
      {/* Formal Hypothesis Tests */}
      <Card
        title="Statistical Hypothesis Testing & Business Questions"
        subtitle="Non-parametric and regression tests selected after Shapiro-Wilk normality & Levene variance checks (alpha = 0.05)"
      >
        <div className="space-y-4">
          {data.hypothesis_tests.map((ht) => (
            <div key={ht.id} className="rounded-xl border border-[#232329] bg-[#0c0c0f] p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    {ht.significant ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                    ) : (
                      <MinusCircle className="h-4 w-4 shrink-0 text-zinc-400" />
                    )}
                    <h4 className="text-sm font-semibold text-zinc-100">{ht.question}</h4>
                  </div>
                  <div className="text-[11px] text-indigo-300">{ht.test_used}</div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={ht.significant ? 'emerald' : 'neutral'}>
                    {ht.significant ? 'Statistically Significant' : 'Not Significant'}
                  </Badge>
                  <Badge variant="cyan">p = {ht.p_value < 0.0001 ? '< 0.0001' : ht.p_value.toFixed(4)}</Badge>
                </div>
              </div>

              <p className="mt-3 text-xs leading-relaxed text-zinc-200">{ht.interpretation}</p>

              <div className="mt-3 grid grid-cols-1 gap-2 border-t border-[#1e1e24] pt-2.5 text-[11px] text-zinc-400 md:grid-cols-2">
                <div>
                  <span className="font-medium text-zinc-300">Assumption Check: </span>
                  {ht.assumptions}
                </div>
                <div className="font-mono text-zinc-300 md:text-right">{ht.confidence_interval_95}</div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Revenue OLS Trend & Outlier Analysis */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {data.revenue_trend && (
          <Card
            className="lg:col-span-6"
            title="Monthly Revenue Trend (OLS Regression)"
            subtitle={`Evaluated across ${data.revenue_trend.months_analyzed} calendar months`}
            action={<TrendingUp className="h-4 w-4 text-indigo-400" />}
          >
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
                <div className="text-zinc-500">Monthly Linear Slope</div>
                <div className="mt-1 font-mono text-lg font-semibold text-zinc-100 tabular-nums">
                  ${data.revenue_trend.monthly_slope_dollars.toLocaleString()}/mo
                </div>
              </div>
              <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
                <div className="text-zinc-500">R² & p-value</div>
                <div className="mt-1 font-mono text-lg font-semibold text-indigo-300 tabular-nums">
                  R²={data.revenue_trend.r_squared} · p={data.revenue_trend.p_value.toFixed(4)}
                </div>
              </div>
              <div className="col-span-2 rounded-lg border border-[#232329] bg-[#0c0c0f] p-3 text-zinc-300">
                Slope 95% CI: [${data.revenue_trend.slope_ci_95[0].toLocaleString()}, ${data.revenue_trend.slope_ci_95[1].toLocaleString()}] —{' '}
                {data.revenue_trend.significant
                  ? `Statistically significant ${data.revenue_trend.direction} trend.`
                  : `No statistically significant linear trend detected (alpha = 0.05).`}
              </div>
            </div>
          </Card>
        )}

        <Card
          className="lg:col-span-6"
          title="Outlier Diagnostics (IQR & Z-Score)"
          subtitle="Quantifying extreme order values and high-spend customer concentration"
          action={<AlertTriangle className="h-4 w-4 text-amber-400" />}
        >
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
              <div className="text-zinc-500">Order IQR Outliers (&gt; ${data.outlier_analysis.order_level.iqr_upper_fence})</div>
              <div className="mt-1 font-mono text-lg font-semibold text-amber-300 tabular-nums">
                {data.outlier_analysis.order_level.iqr_outlier_count} orders ({data.outlier_analysis.order_level.iqr_outlier_pct}%)
              </div>
              <div className="mt-1 text-[11px] text-zinc-400">
                Account for {data.outlier_analysis.order_level.iqr_outlier_revenue_share_pct}% of order revenue
              </div>
            </div>
            <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
              <div className="text-zinc-500">Customer Spend Outliers (&gt; ${data.outlier_analysis.customer_level.iqr_upper_fence})</div>
              <div className="mt-1 font-mono text-lg font-semibold text-indigo-300 tabular-nums">
                {data.outlier_analysis.customer_level.iqr_outlier_count} buyers
              </div>
              <div className="mt-1 text-[11px] text-zinc-400">
                Represent {data.outlier_analysis.customer_level.iqr_outlier_revenue_share_pct}% of total customer spend
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Distribution Diagnostics */}
      <Card
        title="Distribution Analysis & 95% Confidence Intervals"
        subtitle="Skewness, kurtosis, interquartile range, and Shapiro-Wilk normality assessment"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                <th className="pb-2">Metric</th>
                <th className="pb-2 text-right">Mean</th>
                <th className="pb-2 text-right">95% CI (Mean)</th>
                <th className="pb-2 text-right">Median</th>
                <th className="pb-2 text-right">IQR</th>
                <th className="pb-2 text-right">Skewness</th>
                <th className="pb-2 text-right">Shapiro-Wilk Normality</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e1e24]">
              {data.distributions.map((d) => (
                <tr key={d.metric} className="hover:bg-white/[0.02]">
                  <td className="py-2.5 font-medium text-zinc-200">{d.label}</td>
                  <td className="py-2.5 text-right font-mono text-zinc-100 tabular-nums">{d.mean.toLocaleString()}</td>
                  <td className="py-2.5 text-right font-mono text-cyan-300 tabular-nums">
                    [{d.ci_95_mean[0].toLocaleString()}, {d.ci_95_mean[1].toLocaleString()}]
                  </td>
                  <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{d.median.toLocaleString()}</td>
                  <td className="py-2.5 text-right font-mono text-zinc-400 tabular-nums">{d.iqr.toLocaleString()}</td>
                  <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{d.skewness}</td>
                  <td className="py-2.5 text-right">
                    <Badge variant={d.shapiro_normality.is_normal ? 'emerald' : 'amber'}>
                      {d.shapiro_normality.is_normal ? 'Normal' : `Non-normal (p=${d.shapiro_normality.p_value ?? 'N/A'})`}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Spearman Correlation Heatmap */}
      <Card
        title="Spearman Rank Correlation Matrix"
        subtitle="Monotonic relationships across customer behavioral features (chosen for skewed e-commerce metrics)"
      >
        <div className="overflow-x-auto">
          <table className="w-full border-separate border-spacing-1 text-center text-xs">
            <thead>
              <tr className="text-[11px] text-zinc-400">
                <th className="px-2 py-1 text-left">Metric</th>
                {data.correlation_columns.map((c) => (
                  <th key={c} className="px-2 py-1 font-mono">{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.correlations.map((row) => (
                <tr key={String(row.metric)}>
                  <td className="px-2 py-2 text-left font-mono text-zinc-300">{String(row.metric)}</td>
                  {data.correlation_columns.map((c) => {
                    const v = Number(row[c] ?? 0);
                    return (
                      <td key={c} className={`rounded px-2 py-2 font-mono tabular-nums ${corrBg(v)}`}>
                        {v.toFixed(2)}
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
