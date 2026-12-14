import React from 'react';

interface TooltipPayloadItem {
  name?: string;
  value?: number | string;
  color?: string;
  dataKey?: string;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: TooltipPayloadItem[];
  label?: string;
  valueFormatter?: (value: number, name: string) => string;
}

export const CustomTooltip: React.FC<CustomTooltipProps> = ({
  active,
  payload,
  label,
  valueFormatter,
}) => {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 py-2 shadow-xl">
      {label && <div className="mb-1.5 text-[11px] font-medium text-zinc-400">{label}</div>}
      <div className="space-y-1">
        {payload.map((entry, idx) => {
          const valNum = typeof entry.value === 'number' ? entry.value : Number(entry.value ?? 0);
          const name = String(entry.name || entry.dataKey || 'Value');
          const formatted = valueFormatter
            ? valueFormatter(valNum, name)
            : Number.isFinite(valNum)
              ? valNum.toLocaleString(undefined, { maximumFractionDigits: 2 })
              : String(entry.value);

          return (
            <div key={idx} className="flex items-center justify-between gap-4 text-xs">
              <div className="flex items-center gap-2 text-zinc-300">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: entry.color || '#6366f1' }}
                />
                <span>{name}</span>
              </div>
              <span className="font-mono font-medium text-zinc-100 tabular-nums">{formatted}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};
