import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { CheckCircle2, Clock, FileText, GraduationCap, ShieldAlert, TrendingUp, Users, Wallet } from 'lucide-react';
import { api } from '../../api/client';
import { LoadingState, PageHeader, StatCard, StatusBadge } from '../../components/UI';

const COLORS = ['#102a43', '#0d9488', '#3b82f6', '#f59e0b', '#e11d48', '#64748b'];

interface AnalyticsOverview {
  kpis: Record<string, number>;
  status_breakdown: Array<{ status: string; count: number }>;
  program_performance: Array<{ program: string; code: string; applications: number; accepted: number; enrolled: number }>;
  channel_performance: Array<{ channel: string; count: number }>;
  trends: Array<{ month: string; applications: number; accepted: number; enrolled: number }>;
}

interface MLPredictions {
  yield_predictions: Array<{ entity_id: number; label: string; probability: number; risk_band: string; explanation: string[] }>;
  retention_risks: Array<{ entity_id: number; label: string; probability: number; risk_band: string; explanation: string[] }>;
  lead_predictions: Array<{ entity_id: number; label: string; probability: number; risk_band: string; explanation: string[] }>;
  governance_notice: string;
}

export const AdminDashboard: React.FC = () => {
  const { data: overview, isLoading } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/analytics/overview')).data,
  });
  const { data: ml } = useQuery({
    queryKey: ['ml-predictions'],
    queryFn: async () => (await api.get<MLPredictions>('/analytics/ml-predictions')).data,
  });

  if (isLoading || !overview) return <LoadingState message="Loading executive analytics..." />;
  const k = overview.kpis;
  const nonZeroStatus = overview.status_breakdown.filter((s) => s.count > 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admission Administration Dashboard"
        subtitle="Real-time institutional KPIs, pipeline conversion analytics, and transparent ML support"
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Applications" value={k.total_applications} sublabel={`${k.completion_rate_pct}% submitted`} icon={<FileText className="h-5 w-5" />} accent="navy" />
        <StatCard label="Pending Reviews" value={k.pending_reviews} icon={<Clock className="h-5 w-5" />} accent="amber" />
        <StatCard label="Acceptance Rate" value={`${k.acceptance_rate_pct}%`} sublabel={`${k.accepted + k.enrolled} admitted`} icon={<CheckCircle2 className="h-5 w-5" />} accent="teal" />
        <StatCard label="Enrollment Yield" value={`${k.enrollment_yield_pct}%`} sublabel={`${k.enrolled} enrolled`} icon={<GraduationCap className="h-5 w-5" />} accent="blue" />
        <StatCard label="Active CRM Leads" value={k.total_leads} icon={<Users className="h-5 w-5" />} accent="navy" />
        <StatCard label="Waitlisted" value={k.waitlisted} icon={<TrendingUp className="h-5 w-5" />} accent="amber" />
        <StatCard label="Rejected" value={k.rejected} icon={<ShieldAlert className="h-5 w-5" />} accent="rose" />
        <StatCard label="Total Aid Awarded" value={`$${Number(k.total_aid_awarded || 0).toLocaleString()}`} icon={<Wallet className="h-5 w-5" />} accent="teal" />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Application & Enrollment Trend</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={overview.trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="applications" stroke="#102a43" strokeWidth={2.5} name="Applications" />
                <Line type="monotone" dataKey="accepted" stroke="#0d9488" strokeWidth={2.5} name="Accepted" />
                <Line type="monotone" dataKey="enrolled" stroke="#3b82f6" strokeWidth={2} name="Enrolled" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Applications by Program</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.program_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="code" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="applications" fill="#102a43" radius={[4, 4, 0, 0]} name="Applications" />
                <Bar dataKey="accepted" fill="#0d9488" radius={[4, 4, 0, 0]} name="Accepted" />
                <Bar dataKey="enrolled" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Enrolled" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Application Lifecycle Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={nonZeroStatus} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={85} label>
                  {nonZeroStatus.map((_entry, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Recruitment Channel Performance</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.channel_performance} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="channel" width={110} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0d9488" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* ML Predictions */}
      {ml && (
        <div className="enterprise-card p-5 space-y-4">
          <div>
            <h2 className="text-base font-semibold text-navy-900">Predictive ML Decision Support (Transparent)</h2>
            <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-md px-3 py-1.5 mt-2">
              {ml.governance_notice}
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-4">
            <div>
              <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Enrollment Yield Signals</h3>
              <div className="space-y-2">
                {ml.yield_predictions.slice(0, 3).map((p) => (
                  <div key={p.entity_id} className="rounded-lg border border-slate-200 p-3 text-xs space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="font-semibold text-navy-900">App #{p.entity_id}</span>
                      <StatusBadge status={p.risk_band} />
                    </div>
                    <p className="text-teal-700 font-medium">{p.label} ({Math.round(p.probability * 100)}%)</p>
                    <p className="text-slate-500">{p.explanation[0]}</p>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Lead Conversion Likelihood</h3>
              <div className="space-y-2">
                {ml.lead_predictions.slice(0, 3).map((p) => (
                  <div key={p.entity_id} className="rounded-lg border border-slate-200 p-3 text-xs space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="font-semibold text-navy-900">Lead #{p.entity_id}</span>
                      <StatusBadge status={p.risk_band} />
                    </div>
                    <p className="text-blue-700 font-medium">{p.label} ({Math.round(p.probability * 100)}%)</p>
                    <p className="text-slate-500">{p.explanation[0]}</p>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h3 className="text-xs font-bold uppercase text-slate-500 mb-2">Student Retention Alerts</h3>
              <div className="space-y-2">
                {ml.retention_risks.slice(0, 3).map((p) => (
                  <div key={p.entity_id} className="rounded-lg border border-slate-200 p-3 text-xs space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="font-semibold text-navy-900">Student #{p.entity_id}</span>
                      <StatusBadge status={p.risk_band} />
                    </div>
                    <p className="text-slate-800 font-medium">{p.label} ({Math.round(p.probability * 100)}%)</p>
                    <p className="text-slate-500">{p.explanation[0]}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
