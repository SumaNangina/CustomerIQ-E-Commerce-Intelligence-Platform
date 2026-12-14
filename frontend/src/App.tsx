import React, { useEffect, useState } from 'react';
import { api } from './api/client';
import type { DataStatusResponse } from './types/analytics';
import { AppShell } from './components/layout/AppShell';
import type { NavKey } from './components/layout/Sidebar';
import { OverviewPage } from './pages/OverviewPage';
import { DataPipelinePage } from './pages/DataPipelinePage';
import { CustomersPage } from './pages/CustomersPage';
import { SegmentationPage } from './pages/SegmentationPage';
import { CohortsPage } from './pages/CohortsPage';
import { ClvPage } from './pages/ClvPage';
import { ChurnPage } from './pages/ChurnPage';
import { StatsPage } from './pages/StatsPage';
import { AiAssistantPage } from './pages/AiAssistantPage';

export function App() {
  const [activePage, setActivePage] = useState<NavKey>('overview');
  const [dataStatus, setDataStatus] = useState<DataStatusResponse | null>(null);
  const [globalSearch, setGlobalSearch] = useState('');

  const refreshDataStatus = async () => {
    try {
      const res = await api.getDataStatus();
      setDataStatus(res);
    } catch {
      // backend might still be booting; pages show clear retry state
    }
  };

  useEffect(() => {
    refreshDataStatus();
  }, []);

  const handleSearchSubmit = (q: string) => {
    setGlobalSearch(q);
    setActivePage('customers');
  };

  return (
    <AppShell
      activePage={activePage}
      onNavigate={setActivePage}
      metadata={dataStatus?.metadata ?? null}
      globalSearch={globalSearch}
      onSearchSubmit={handleSearchSubmit}
    >
      {activePage === 'overview' && <OverviewPage dataStatus={dataStatus} />}
      {activePage === 'data' && (
        <DataPipelinePage dataStatus={dataStatus} onDatasetChanged={refreshDataStatus} />
      )}
      {activePage === 'customers' && (
        <CustomersPage dataStatus={dataStatus} initialSearch={globalSearch} />
      )}
      {activePage === 'segmentation' && <SegmentationPage dataStatus={dataStatus} />}
      {activePage === 'cohorts' && <CohortsPage dataStatus={dataStatus} />}
      {activePage === 'clv' && <ClvPage dataStatus={dataStatus} />}
      {activePage === 'churn' && <ChurnPage dataStatus={dataStatus} />}
      {activePage === 'stats' && <StatsPage dataStatus={dataStatus} />}
      {activePage === 'ai' && <AiAssistantPage dataStatus={dataStatus} />}
    </AppShell>
  );
}

export default App;
