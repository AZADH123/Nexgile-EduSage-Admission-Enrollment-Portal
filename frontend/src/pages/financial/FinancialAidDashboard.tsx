import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import { Award, CheckCircle, DollarSign, Plus, Wallet } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatCard, StatusBadge } from '../../components/UI';
import type { Scholarship, ScholarshipApplication } from '../../types';

interface FinSummary {
  total_budget: number;
  total_awarded: number;
  remaining_budget: number;
  total_applications: number;
  pending_verifications: number;
  awards_count: number;
  gross_tuition_projection: number;
  net_tuition_projection: number;
  distribution_by_category: Array<{ category: string; amount: number }>;
}

export const FinancialAidDashboard: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [newSchol, setNewSchol] = useState(false);
  const [sForm, setSForm] = useState({ name: '', code: '', category: 'MERIT', amount: '10000', total_budget: '100000', min_gpa: '3.2', description: '' });
  const [awardApp, setAwardApp] = useState<ScholarshipApplication | null>(null);
  const [awardAmount, setAwardAmount] = useState('');

  const { data: summary, isLoading } = useQuery({
    queryKey: ['fin-summary'],
    queryFn: async () => (await api.get<FinSummary>('/financial-aid/summary')).data,
  });
  const { data: scholarships } = useQuery({
    queryKey: ['scholarships'],
    queryFn: async () => (await api.get<Scholarship[]>('/scholarships')).data,
  });
  const { data: apps } = useQuery({
    queryKey: ['fin-apps'],
    queryFn: async () => (await api.get<ScholarshipApplication[]>('/scholarships/applications')).data,
  });

  if (isLoading || !summary) return <LoadingState />;

  const createScholarship = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/scholarships', { ...sForm, amount: Number(sForm.amount), total_budget: Number(sForm.total_budget), min_gpa: Number(sForm.min_gpa) });
      setNewSchol(false);
      qc.invalidateQueries({ queryKey: ['scholarships'] });
      qc.invalidateQueries({ queryKey: ['fin-summary'] });
      notify('Scholarship created!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const issueAward = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!awardApp) return;
    try {
      await api.post('/financial-aid/awards', {
        scholarship_application_id: awardApp.id,
        awarded_amount: Number(awardAmount),
        award_type: 'SCHOLARSHIP',
        disbursement_term: 'Fall 2027',
      });
      setAwardApp(null);
      qc.invalidateQueries({ queryKey: ['fin-apps'] });
      qc.invalidateQueries({ queryKey: ['fin-summary'] });
      notify('Financial aid award issued!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Financial Aid & Scholarships"
        subtitle="Verify financial need, disburse awards, and forecast net tuition revenue"
        action={<button onClick={() => setNewSchol(true)} className="btn-teal"><Plus className="h-4 w-4" /> Create Scholarship</button>}
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Aid Awarded" value={`$${summary.total_awarded.toLocaleString()}`} icon={<Award className="h-5 w-5" />} accent="teal" />
        <StatCard label="Pending Verifications" value={summary.pending_verifications} icon={<CheckCircle className="h-5 w-5" />} accent="amber" />
        <StatCard label="Remaining Budget" value={`$${summary.remaining_budget.toLocaleString()}`} icon={<Wallet className="h-5 w-5" />} accent="navy" />
        <StatCard label="Net Tuition Forecast" value={`$${summary.net_tuition_projection.toLocaleString()}`} icon={<DollarSign className="h-5 w-5" />} accent="blue" />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Aid Distribution by Category</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.distribution_by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="amount" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5 space-y-2.5">
          <h2 className="text-sm font-semibold text-navy-900">Active Scholarship Programs</h2>
          {(scholarships || []).map((s) => (
            <div key={s.id} className="rounded-lg border border-slate-200 p-3 flex items-center justify-between text-xs">
              <div><div className="font-semibold text-navy-900">{s.name}</div><div className="text-slate-500">{s.category} • Min GPA {s.min_gpa} • {s.awarded_count}/{s.max_awards} awarded</div></div>
              <span className="font-bold text-teal-700">${s.amount.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="enterprise-card p-5 overflow-x-auto">
        <h2 className="text-base font-semibold text-navy-900 mb-3">Scholarship Applications Queue</h2>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs uppercase text-slate-500 border-b"><th className="py-2">Student</th><th>Scholarship</th><th>GPA</th><th>Need Verified</th><th>Status</th><th className="text-right">Action</th></tr></thead>
          <tbody className="divide-y divide-slate-100">
            {(apps || []).map((sa) => (
              <tr key={sa.id}>
                <td className="py-2.5 font-medium">{sa.student_name}</td>
                <td className="text-xs">{sa.scholarship_name}</td>
                <td>{sa.student_gpa?.toFixed(2) ?? '—'}</td>
                <td className="text-xs">{sa.financial_need_verified ? 'Yes' : 'Pending'}</td>
                <td><StatusBadge status={sa.status} /></td>
                <td className="text-right">
                  {!sa.award && (
                    <button onClick={() => { setAwardApp(sa); setAwardAmount(String(sa.scholarship_amount || 10000)); }} className="btn-teal text-xs py-1 px-2.5">Issue Award</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={newSchol} title="Create Scholarship Program" onClose={() => setNewSchol(false)}>
        <form onSubmit={createScholarship} className="space-y-3">
          <input required className="input-field" placeholder="Scholarship Name" value={sForm.name} onChange={(e) => setSForm({ ...sForm, name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <input required className="input-field" placeholder="Code" value={sForm.code} onChange={(e) => setSForm({ ...sForm, code: e.target.value })} />
            <select className="input-field" value={sForm.category} onChange={(e) => setSForm({ ...sForm, category: e.target.value })}>
              {['MERIT', 'NEED', 'DIVERSITY', 'ATHLETIC'].map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <input type="number" className="input-field" placeholder="Award Amount" value={sForm.amount} onChange={(e) => setSForm({ ...sForm, amount: e.target.value })} />
            <input type="number" step="0.1" max="4" className="input-field" placeholder="Min GPA" value={sForm.min_gpa} onChange={(e) => setSForm({ ...sForm, min_gpa: e.target.value })} />
          </div>
          <textarea rows={2} className="input-field" placeholder="Description" value={sForm.description} onChange={(e) => setSForm({ ...sForm, description: e.target.value })} />
          <button type="submit" className="btn-teal w-full">Save Scholarship</button>
        </form>
      </Modal>

      <Modal open={Boolean(awardApp)} title={`Issue Award — ${awardApp?.student_name || ''}`} onClose={() => setAwardApp(null)} maxWidth="max-w-md">
        <form onSubmit={issueAward} className="space-y-4">
          <input required type="number" className="input-field" value={awardAmount} onChange={(e) => setAwardAmount(e.target.value)} placeholder="Award amount USD" />
          <button type="submit" className="btn-teal w-full">Confirm & Notify Student</button>
        </form>
      </Modal>
    </div>
  );
};
