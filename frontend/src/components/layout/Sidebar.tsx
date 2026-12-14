import React from 'react';
import {
  LayoutDashboard,
  Database,
  Users,
  Layers,
  Grid3X3,
  TrendingUp,
  ShieldAlert,
  FlaskConical,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  Activity,
} from 'lucide-react';

export type NavKey =
  | 'overview'
  | 'data'
  | 'customers'
  | 'segmentation'
  | 'cohorts'
  | 'clv'
  | 'churn'
  | 'stats'
  | 'ai';

interface SidebarProps {
  activePage: NavKey;
  onSelect: (page: NavKey) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
}

const NAV_ITEMS: { key: NavKey; label: string; icon: React.ComponentType<{ className?: string }>; section?: string }[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard, section: 'Analytics' },
  { key: 'customers', label: 'Customers', icon: Users },
  { key: 'segmentation', label: 'RFM Segmentation', icon: Layers, section: 'Intelligence' },
  { key: 'cohorts', label: 'Cohorts & Retention', icon: Grid3X3 },
  { key: 'clv', label: 'Customer LTV', icon: TrendingUp },
  { key: 'churn', label: 'Churn Prediction', icon: ShieldAlert },
  { key: 'stats', label: 'Statistical Analysis', icon: FlaskConical, section: 'Science & AI' },
  { key: 'ai', label: 'AI BI Assistant', icon: Sparkles },
  { key: 'data', label: 'Data Pipeline', icon: Database, section: 'Platform' },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onSelect,
  collapsed,
  onToggleCollapse,
}) => {
  return (
    <aside
      className={`flex h-screen shrink-0 flex-col border-r border-[#232329] bg-[#0c0c0f] transition-all duration-200 ${
        collapsed ? 'w-[68px]' : 'w-[240px]'
      }`}
    >
      {/* Brand */}
      <div className="flex h-14 items-center justify-between border-b border-[#232329] px-3.5">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-indigo-500/30 bg-indigo-500/15 text-indigo-400">
            <Activity className="h-4 w-4" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-sm font-semibold tracking-tight text-zinc-100">CustomerIQ</div>
              <div className="text-[10px] font-medium uppercase tracking-wider text-zinc-500">
                Intelligence Suite
              </div>
            </div>
          )}
        </div>
        <button
          onClick={onToggleCollapse}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="rounded-md p-1 text-zinc-500 transition hover:bg-zinc-800 hover:text-zinc-200"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Nav links */}
      <nav className="flex-1 space-y-1 overflow-y-auto px-2.5 py-3">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.key;
          return (
            <React.Fragment key={item.key}>
              {!collapsed && item.section && (
                <div className="px-2.5 pb-1 pt-3 text-[10px] font-semibold uppercase tracking-wider text-zinc-500 first:pt-0">
                  {item.section}
                </div>
              )}
              <button
                onClick={() => onSelect(item.key)}
                title={collapsed ? item.label : undefined}
                className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13px] font-medium transition ${
                  active
                    ? 'border border-indigo-500/25 bg-indigo-500/10 text-zinc-50'
                    : 'border border-transparent text-zinc-400 hover:bg-zinc-800/50 hover:text-zinc-200'
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-indigo-400' : 'text-zinc-500'}`} />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </button>
            </React.Fragment>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="border-t border-[#232329] p-3 text-[11px] text-zinc-500">
          <div className="flex items-center justify-between">
            <span>ML Engine</span>
            <span className="inline-flex items-center gap-1.5 text-emerald-400">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Ready
            </span>
          </div>
          <div className="mt-1 text-[10px] text-zinc-600">Scikit-learn · XGBoost · SHAP</div>
        </div>
      )}
    </aside>
  );
};
