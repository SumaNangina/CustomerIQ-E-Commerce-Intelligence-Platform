import type {
  DataStatusResponse,
  OverviewResponse,
  RfmResponse,
  CohortResponse,
  ClvResponse,
  ChurnResponse,
  StatsResponse,
} from '../types/analytics';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let message = `API Error ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) message = err.detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  getDataStatus: () => request<DataStatusResponse>('/data/status'),
  getDataPreview: (limit = 50, offset = 0) =>
    request<{ total_rows: number; offset: number; limit: number; rows: Record<string, any>[] }>(
      `/data/preview?limit=${limit}&offset=${offset}`
    ),
  uploadDataset: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<{ status: string; metadata: any }>('/data/upload', { method: 'POST', body: form });
  },
  loadDemoDataset: () => request<{ status: string; metadata: any }>('/data/load-demo', { method: 'POST' }),
  fetchUciDataset: () => request<{ status: string; metadata: any }>('/data/fetch-uci', { method: 'POST' }),

  getOverview: (params: { start_date?: string; end_date?: string; country?: string; product?: string }) => {
    const qs = new URLSearchParams();
    if (params.start_date) qs.set('start_date', params.start_date);
    if (params.end_date) qs.set('end_date', params.end_date);
    if (params.country && params.country !== 'all') qs.set('country', params.country);
    if (params.product && params.product !== 'all') qs.set('product', params.product);
    const q = qs.toString();
    return request<OverviewResponse>(`/overview${q ? `?${q}` : ''}`);
  },

  getCustomers: (params: { search?: string; country?: string; segment?: string; risk_tier?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set('search', params.search);
    if (params.country && params.country !== 'all') qs.set('country', params.country);
    if (params.segment && params.segment !== 'all') qs.set('segment', params.segment);
    if (params.risk_tier && params.risk_tier !== 'all') qs.set('risk_tier', params.risk_tier);
    if (params.limit) qs.set('limit', String(params.limit));
    if (params.offset) qs.set('offset', String(params.offset));
    return request<{ total: number; offset: number; limit: number; customers: any[] }>(`/customers?${qs.toString()}`);
  },

  getRfm: (nClusters?: number) =>
    request<RfmResponse>(nClusters ? `/rfm?n_clusters=${nClusters}` : '/rfm'),

  getCohorts: () => request<CohortResponse>('/cohorts'),

  getClv: (horizonMonths = 12) => request<ClvResponse>(`/clv?horizon_months=${horizonMonths}`),

  getChurn: (inactivityThreshold = 90) =>
    request<ChurnResponse>(`/churn?inactivity_threshold=${inactivityThreshold}`),

  getStats: () => request<StatsResponse>('/stats'),

  askAi: (question: string) =>
    request<{ answer: string; mode: string; citations: string[]; demo_notice: boolean }>('/ai/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    }),

  getAiBriefing: () =>
    request<{
      is_demo: boolean;
      executive_summary: { answer: string; citations: string[] };
      segment_insights: { answer: string; citations: string[] };
      retention_recommendations: { answer: string; citations: string[] };
      churn_report: { answer: string; citations: string[] };
    }>('/ai/briefing'),

  exportUrls: {
    customers: (params: { search?: string; country?: string; segment?: string; risk_tier?: string }) => {
      const qs = new URLSearchParams();
      if (params.search) qs.set('search', params.search);
      if (params.country && params.country !== 'all') qs.set('country', params.country);
      if (params.segment && params.segment !== 'all') qs.set('segment', params.segment);
      if (params.risk_tier && params.risk_tier !== 'all') qs.set('risk_tier', params.risk_tier);
      return `${API_BASE}/customers/export?${qs.toString()}`;
    },
    rfm: (nClusters?: number) => `${API_BASE}/rfm/export${nClusters ? `?n_clusters=${nClusters}` : ''}`,
    cohorts: () => `${API_BASE}/cohorts/export`,
    clv: (horizonMonths = 12) => `${API_BASE}/clv/export?horizon_months=${horizonMonths}`,
    churn: (threshold = 90) => `${API_BASE}/churn/export?inactivity_threshold=${threshold}`,
    executivePdf: () => `${API_BASE}/reports/executive-pdf`,
  },
};
