import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell,
} from 'recharts';
import { Download, ShieldAlert, Cpu, Activity, AlertCircle } from 'lucide-react';
import { api } from '../api/client';
import type { ChurnResponse, DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { KpiCard } from '../components/ui/KpiCard';
import { Badge } from '../components/ui/Badge';
import { LoadingState, ErrorState } from '../components/ui/LoadingState';
import { CustomTooltip } from '../components/charts/CustomTooltip';

export const ChurnPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [threshold, setThreshold] = useState(90);
  const [selectedModel, setSelectedModel] = useState<string | null>(null);
  const [data, setData] = useState<ChurnResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (t = threshold) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getChurn(t);
      setData(res);
      setSelectedModel(res.config.best_model);
    } catch (e: any) {
      setError(e.message || 'Failed to train churn models.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(threshold);
  }, [threshold, dataStatus?.metadata?.id]);

  if (loading) return <LoadingState label="Running time-aware split, training LR/RF/XGBoost, and computing SHAP explanations..." />;
  if (error || !data) return <ErrorState message={error || 'No churn predictions'} onRetry={() => load(threshold)} />;

  const activeModel = data.models_comparison.find((m) => m.model === selectedModel) || data.models_comparison[0];

  // Combine ROC curve series by sorting/interpolating or plotting individual scatter/line series
  const rocSeries = [
    { key: 'Logistic Regression', color: '#22d3ee', pts: data.roc_curves['Logistic Regression'] || [] },
    { key: 'Random Forest', color: '#10b981', pts: data.roc_curves['Random Forest'] || [] },
    { key: 'XGBoost', color: '#6366f1', pts: data.roc_curves['XGBoost'] || [] },
  ];

  return (
    <div className="space-y-5">
      {/* Methodology & Config */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#232329] bg-[#111114] p-4">
        <div className="max-w-3xl space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-zinc-200">Time-Aware Churn Risk Pipeline</span>
            <Badge variant="indigo">Cutoff: {data.config.cutoff_date}</Badge>
            <Badge variant="cyan">Best Model: {data.config.best_model}</Badge>
            <Badge variant="neutral">Inactivity Base Rate: {data.config.positive_inactivity_rate_pct}%</Badge>
          </div>
          <p className="text-xs text-zinc-400">{data.methodology}</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-zinc-400">Inactivity Threshold:</span>
            <select
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
              className="h-8 rounded-lg border border-[#232329] bg-[#09090b] px-2.5 text-xs text-zinc-200"
            >
              <option value={45}>45 Days</option>
              <option value={60}>60 Days</option>
              <option value={90}>90 Days</option>
              <option value={120}>120 Days</option>
            </select>
          </div>
          <a
            href={api.exportUrls.churn(threshold)}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 hover:border-indigo-500/40"
          >
            <Download className="h-3.5 w-3.5 text-indigo-400" />
            Export Predictions CSV
          </a>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Elevated Predicted Risk"
          value={data.risk_summary.elevated_risk_count.toLocaleString()}
          sublabel="Probability >= 70% (not confirmed churn)"
          icon={ShieldAlert}
          tone="rose"
        />
        <KpiCard
          label="Moderate Predicted Risk"
          value={data.risk_summary.moderate_risk_count.toLocaleString()}
          sublabel="Probability between 45% and 70%"
          icon={AlertCircle}
          tone="amber"
        />
        <KpiCard
          label="Mean Risk Score"
          value={`${data.risk_summary.avg_predicted_risk_pct}%`}
          sublabel={`Across ${data.risk_summary.total_scored_customers} active-universe customers`}
          icon={Activity}
          tone="cyan"
        />
        <KpiCard
          label="Top Model ROC-AUC"
          value={(data.models_comparison.find((m) => m.model === data.config.best_model)?.roc_auc ?? 0).toFixed(3)}
          sublabel={data.config.best_model}
          icon={Cpu}
          tone="indigo"
        />
      </div>

      {/* Model Comparison Table + Confusion Matrix */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card
          className="lg:col-span-7"
          title="Model Evaluation Comparison (Validation Split)"
          subtitle="Click a model row to inspect its confusion matrix"
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                  <th className="pb-2">Model</th>
                  <th className="pb-2 text-right">Precision</th>
                  <th className="pb-2 text-right">Recall</th>
                  <th className="pb-2 text-right">F1-Score</th>
                  <th className="pb-2 text-right">ROC-AUC</th>
                  <th className="pb-2 text-right">PR-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e1e24]">
                {data.models_comparison.map((m) => {
                  const isSel = m.model === activeModel?.model;
                  const isBest = m.model === data.config.best_model;
                  return (
                    <tr
                      key={m.model}
                      onClick={() => setSelectedModel(m.model)}
                      className={`cursor-pointer transition ${isSel ? 'bg-indigo-500/10' : 'hover:bg-white/[0.02]'}`}
                    >
                      <td className="py-3 font-medium text-zinc-100">
                        <div className="flex items-center gap-2">
                          <span>{m.model}</span>
                          {isBest && <Badge variant="emerald">Best</Badge>}
                        </div>
                      </td>
                      <td className="py-3 text-right font-mono text-zinc-300 tabular-nums">{m.precision.toFixed(3)}</td>
                      <td className="py-3 text-right font-mono text-zinc-300 tabular-nums">{m.recall.toFixed(3)}</td>
                      <td className="py-3 text-right font-mono text-zinc-200 tabular-nums">{m.f1_score.toFixed(3)}</td>
                      <td className="py-3 text-right font-mono font-semibold text-indigo-300 tabular-nums">{m.roc_auc.toFixed(3)}</td>
                      <td className="py-3 text-right font-mono text-cyan-300 tabular-nums">{m.pr_auc.toFixed(3)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>

        {activeModel && (
          <Card
            className="lg:col-span-5"
            title={`Confusion Matrix — ${activeModel.model}`}
            subtitle="Validation outcome counts (Predicted vs Actual Inactivity)"
          >
            <div className="grid grid-cols-2 gap-3 text-center">
              <div className="rounded-lg border border-emerald-500/25 bg-emerald-500/10 p-3.5">
                <div className="text-[11px] text-emerald-300">True Negative (Retained)</div>
                <div className="mt-1 font-mono text-2xl font-semibold text-zinc-50 tabular-nums">
                  {activeModel.confusion_matrix.tn}
                </div>
              </div>
              <div className="rounded-lg border border-amber-500/25 bg-amber-500/10 p-3.5">
                <div className="text-[11px] text-amber-300">False Positive (False Alarm)</div>
                <div className="mt-1 font-mono text-2xl font-semibold text-zinc-50 tabular-nums">
                  {activeModel.confusion_matrix.fp}
                </div>
              </div>
              <div className="rounded-lg border border-rose-500/25 bg-rose-500/10 p-3.5">
                <div className="text-[11px] text-rose-300">False Negative (Missed Risk)</div>
                <div className="mt-1 font-mono text-2xl font-semibold text-zinc-50 tabular-nums">
                  {activeModel.confusion_matrix.fn}
                </div>
              </div>
              <div className="rounded-lg border border-indigo-500/25 bg-indigo-500/10 p-3.5">
                <div className="text-[11px] text-indigo-300">True Positive (Caught Risk)</div>
                <div className="mt-1 font-mono text-2xl font-semibold text-zinc-50 tabular-nums">
                  {activeModel.confusion_matrix.tp}
                </div>
              </div>
            </div>
          </Card>
        )}
      </div>

      {/* ROC Curve + Global SHAP Explainability */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card
          className="lg:col-span-6"
          title="ROC Curves Across Classifiers"
          subtitle="True Positive Rate vs False Positive Rate on held-out time-aware validation set"
        >
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  dataKey="fpr"
                  domain={[0, 1]}
                  stroke="#71717a"
                  fontSize={11}
                  label={{ value: 'False Positive Rate', position: 'insideBottom', offset: -4, fill: '#71717a', fontSize: 11 }}
                />
                <YAxis
                  type="number"
                  dataKey="tpr"
                  domain={[0, 1]}
                  stroke="#71717a"
                  fontSize={11}
                />
                <Tooltip content={<CustomTooltip valueFormatter={(v) => v.toFixed(3)} />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {rocSeries.map((s) => (
                  <Line
                    key={s.key}
                    data={s.pts}
                    type="monotone"
                    dataKey="tpr"
                    name={s.key}
                    stroke={s.color}
                    strokeWidth={2}
                    dot={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card
          className="lg:col-span-6"
          title="SHAP Global Feature Importance"
          subtitle="Mean absolute SHAP attribution driving churn risk predictions"
        >
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.shap_global_importance} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid stroke="#232329" strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" stroke="#71717a" fontSize={11} />
                <YAxis type="category" dataKey="label" stroke="#a1a1aa" fontSize={10} width={170} tickLine={false} />
                <Tooltip content={<CustomTooltip valueFormatter={(v) => v.toFixed(4)} />} />
                <Bar dataKey="mean_abs_shap" name="Mean |SHAP|" radius={[0, 4, 4, 0]}>
                  {data.shap_global_importance.map((item, idx) => (
                    <Cell key={item.feature} fill={idx === 0 ? '#f43f5e' : idx < 3 ? '#6366f1' : '#22d3ee'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Elevated Risk Customer Table with SHAP Drivers */}
      <Card
        title="Customers with Elevated Predicted Churn Risk"
        subtitle="Scores reflect predicted probability of future inactivity (not confirmed churn), paired with per-customer SHAP drivers"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                <th className="pb-2">Customer</th>
                <th className="pb-2">Country</th>
                <th className="pb-2 text-right">Recency</th>
                <th className="pb-2 text-right">Freq</th>
                <th className="pb-2 text-right">Monetary</th>
                <th className="pb-2 text-right">Predicted Risk</th>
                <th className="pb-2 pl-4">Top SHAP Prediction Drivers</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1e1e24]">
              {data.at_risk_customers.slice(0, 35).map((c) => (
                <tr key={c.customer_id} className="hover:bg-white/[0.02]">
                  <td className="py-2.5 font-mono font-medium text-indigo-300">{c.customer_id}</td>
                  <td className="py-2.5 text-zinc-300">{c.country}</td>
                  <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{c.recency_days}d</td>
                  <td className="py-2.5 text-right font-mono text-zinc-300 tabular-nums">{c.frequency}</td>
                  <td className="py-2.5 text-right font-mono text-zinc-200 tabular-nums">${c.monetary.toLocaleString()}</td>
                  <td className="py-2.5 text-right">
                    <Badge
                      variant={
                        c.churn_risk_probability >= 0.7 ? 'rose' : c.churn_risk_probability >= 0.45 ? 'amber' : 'emerald'
                      }
                    >
                      {(c.churn_risk_probability * 100).toFixed(1)}%
                    </Badge>
                  </td>
                  <td className="py-2.5 pl-4 text-[11px] text-zinc-400">
                    {c.top_drivers.join(' · ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
