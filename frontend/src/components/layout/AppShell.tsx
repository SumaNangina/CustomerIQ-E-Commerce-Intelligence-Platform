import React, { useState } from 'react';
import { Sidebar, NavKey } from './Sidebar';
import { Topbar } from './Topbar';
import { DataBanner } from '../ui/DataBanner';
import type { DatasetMetadata } from '../../types/analytics';

interface AppShellProps {
  activePage: NavKey;
  onNavigate: (page: NavKey) => void;
  metadata: DatasetMetadata | null;
  globalSearch: string;
  onSearchSubmit: (q: string) => void;
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({
  activePage,
  onNavigate,
  metadata,
  globalSearch,
  onSearchSubmit,
  children,
}) => {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#09090b] text-zinc-100">
      <Sidebar
        activePage={activePage}
        onSelect={onNavigate}
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((c) => !c)}
      />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Topbar
          activePage={activePage}
          metadata={metadata}
          globalSearch={globalSearch}
          onSearchSubmit={onSearchSubmit}
          onNavigate={onNavigate}
        />
        <main className="flex-1 overflow-y-auto px-6 py-5">
          <div className="mx-auto max-w-[1440px]">
            <DataBanner metadata={metadata} onNavigateData={() => onNavigate('data')} />
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};
