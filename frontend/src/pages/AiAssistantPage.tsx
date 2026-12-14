import React, { useEffect, useState } from 'react';
import { Send, Sparkles, BookOpen, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';
import type { DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState } from '../components/ui/LoadingState';

const SUGGESTED_QUESTIONS = [
  'What are the biggest customer retention problems?',
  'Which customer segment generates the highest revenue?',
  'Why are customers becoming inactive?',
  'What should the business do to retain high-value customers?',
  "Summarize this month's performance.",
];

interface ChatMsg {
  role: 'user' | 'assistant';
  text: string;
  citations?: string[];
  mode?: string;
}

export const AiAssistantPage: React.FC<{ dataStatus: DataStatusResponse | null }> = ({ dataStatus }) => {
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [asking, setAsking] = useState(false);
  const [briefing, setBriefing] = useState<any>(null);
  const [loadingBriefing, setLoadingBriefing] = useState(true);

  useEffect(() => {
    const loadBriefing = async () => {
      setLoadingBriefing(true);
      try {
        const res = await api.getAiBriefing();
        setBriefing(res);
      } catch {
        // ignore
      } finally {
        setLoadingBriefing(false);
      }
    };
    loadBriefing();
  }, [dataStatus?.metadata?.id]);

  const ask = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || asking) return;
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setAsking(true);
    try {
      const res = await api.askAi(trimmed);
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: res.answer, citations: res.citations, mode: res.mode },
      ]);
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Error querying analytics assistant: ${e.message}` },
      ]);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Grounding Guarantee */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-500/25 bg-indigo-500/[0.06] px-4 py-3 text-xs text-indigo-200">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-4 w-4 shrink-0 text-indigo-400" />
          <span>
            <strong className="text-indigo-100">Strictly Grounded Analytics Intelligence:</strong> Every figure cited by the
            assistant comes directly from the computed RFM, Cohort, CLV, Churn, and Statistical engines.
          </span>
        </div>
        <Badge variant="indigo">Zero Hallucinated Metrics</Badge>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Interactive Assistant */}
        <Card
          className="flex flex-col lg:col-span-7"
          title="Ask CustomerIQ Analytics Assistant"
          subtitle="Query customer retention, revenue concentration, churn drivers, and executive summaries"
        >
          <div className="mb-3 flex flex-wrap gap-1.5">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                onClick={() => ask(q)}
                className="rounded-lg border border-[#2e2e36] bg-[#18181c] px-2.5 py-1 text-[11px] text-zinc-300 transition hover:border-indigo-500/40 hover:text-zinc-100"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto rounded-lg border border-[#232329] bg-[#09090b] p-4 min-h-[320px] max-h-[440px]">
            {messages.length === 0 && (
              <div className="flex h-full min-h-[260px] flex-col items-center justify-center text-center text-xs text-zinc-500">
                <Sparkles className="mb-2 h-5 w-5 text-indigo-400" />
                <p>Select a question above or type your own business query below.</p>
              </div>
            )}
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`rounded-lg p-3 text-xs leading-relaxed ${
                  m.role === 'user'
                    ? 'ml-10 border border-indigo-500/30 bg-indigo-500/10 text-zinc-100'
                    : 'mr-6 border border-[#232329] bg-[#111114] text-zinc-200 whitespace-pre-line'
                }`}
              >
                <div>{m.text}</div>
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-[#232329] pt-2 text-[10px] text-zinc-400">
                    <span>Sources:</span>
                    {m.citations.map((c) => (
                      <Badge key={c} variant="neutral">{c}</Badge>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {asking && <div className="text-xs text-indigo-300">Synthesizing computed analytical results...</div>}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              ask(input);
            }}
            className="mt-3 flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about retention, segments, CLV concentration, or churn drivers..."
              className="h-9 flex-1 rounded-lg border border-[#232329] bg-[#09090b] px-3 text-xs text-zinc-100 outline-none focus:border-indigo-500"
            />
            <button
              type="submit"
              disabled={asking || input.trim().length < 3}
              className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-indigo-600 px-4 text-xs font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Ask
            </button>
          </form>
        </Card>

        {/* Automated Executive Briefings */}
        <Card
          className="lg:col-span-5"
          title="Automated Intelligence Briefings"
          subtitle="Pre-computed narratives across key analytical pillars"
          action={<BookOpen className="h-4 w-4 text-cyan-400" />}
        >
          {loadingBriefing ? (
            <LoadingState label="Generating grounded executive briefings..." />
          ) : briefing ? (
            <div className="space-y-3 max-h-[510px] overflow-y-auto pr-1">
              {[
                { title: 'Executive Summary', body: briefing.executive_summary?.answer },
                { title: 'Segment Revenue Insights', body: briefing.segment_insights?.answer },
                { title: 'Retention Recommendations', body: briefing.retention_recommendations?.answer },
                { title: 'Churn & High-Value Action Plan', body: briefing.churn_report?.answer },
              ].map((sec) => (
                <div key={sec.title} className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
                  <div className="mb-1.5 text-xs font-semibold text-indigo-300">{sec.title}</div>
                  <div className="whitespace-pre-line text-[11px] leading-relaxed text-zinc-300">{sec.body}</div>
                </div>
              ))}
            </div>
          ) : null}
        </Card>
      </div>
    </div>
  );
};
