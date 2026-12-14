import React from 'react';
import { motion } from 'framer-motion';
import { LucideIcon } from 'lucide-react';

interface KpiCardProps {
  label: string;
  value: string;
  sublabel?: string;
  icon: LucideIcon;
  tone?: 'indigo' | 'emerald' | 'cyan' | 'amber' | 'rose';
}

const TONE_MAP = {
  indigo: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/20',
  emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  amber: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  rose: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
};

export const KpiCard: React.FC<KpiCardProps> = ({ label, value, sublabel, icon: Icon, tone = 'indigo' }) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="group rounded-xl border border-[#232329] bg-[#111114] p-4 transition-colors hover:border-[#32323c]"
    >
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-zinc-400">{label}</span>
        <span className={`flex h-7 w-7 items-center justify-center rounded-lg border ${TONE_MAP[tone]}`}>
          <Icon className="h-3.5 w-3.5" />
        </span>
      </div>
      <div className="mt-2.5 text-2xl font-semibold tracking-tight text-zinc-50 tabular-nums">{value}</div>
      {sublabel && <div className="mt-1 text-xs text-zinc-500">{sublabel}</div>}
    </motion.div>
  );
};
