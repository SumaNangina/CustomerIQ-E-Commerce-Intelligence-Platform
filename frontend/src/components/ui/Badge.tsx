import React from 'react';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'neutral' | 'indigo' | 'emerald' | 'amber' | 'rose' | 'cyan';
}

const VARIANTS = {
  neutral: 'border-zinc-700/80 bg-zinc-800/60 text-zinc-300',
  indigo: 'border-indigo-500/30 bg-indigo-500/10 text-indigo-300',
  emerald: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  amber: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  rose: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
  cyan: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300',
};

export const Badge: React.FC<BadgeProps> = ({ children, variant = 'neutral' }) => (
  <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium ${VARIANTS[variant]}`}>
    {children}
  </span>
);
