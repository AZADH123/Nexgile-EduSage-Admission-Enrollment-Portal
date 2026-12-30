import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Sparkles, Wallet } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { Modal, PageHeader, StatusBadge } from '../../components/UI';
import type { Scholarship, ScholarshipApplication } from '../../types';

export const StudentScholarshipsPage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [applying, setApplying] = useState<Scholarship | null>(null);
  const [essay, setEssay] = useState('');
  const [income, setIncome] = useState('');

  const { data: scholarships } = useQuery({
    queryKey: ['scholarships'],
    queryFn: async () => (await api.get<Scholarship[]>('/scholarships')).data,
  });
  const { data: myApps } = useQuery({
    queryKey: ['my-schol-apps'],
    queryFn: async () => (await api.get<ScholarshipApplication[]>('/scholarships/applications')).data,
  });
  const { data: recs } = useQuery({
    queryKey: ['schol-recs'],
    queryFn: async () => (await api.get<Array<{ scholarship_id: number; name: string; amount: number; match_probability: number; explanation: string[] }>>('/analytics/scholarship-recommendations')).data,
  });

  const submitApplication = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!applying) return;
    try {
      await api.post('/scholarships/applications', {
        scholarship_id: applying.id,
        essay,
        household_income: income ? Number(income) : undefined,
      });
      qc.invalidateQueries({ queryKey: ['my-schol-apps'] });
      setApplying(null);
      setEssay('');
      setIncome('');
      notify('Scholarship application submitted!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Scholarships & Financial Aid" subtitle="Explore personalized matches, apply for funding, and view awards" />

      {(recs || []).length > 0 && (
        <div className="enterprise-card p-5 space-y-3 border-teal-200 bg-teal-50/30">
          <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-1.5">
            <Sparkles className="h-4 w-4 text-teal-600" /> AI-Recommended Matches (Advisory)
          </h2>
          <div className="grid md:grid-cols-3 gap-3">
            {(recs || []).map((r) => (
              <div key={r.scholarship_id} className="bg-white rounded-lg border border-slate-200 p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-navy-900">{r.name}</span>
                  <span className="font-bold text-teal-700">{Math.round(r.match_probability * 100)}%</span>
                </div>
                <p className="text-slate-500">{r.explanation.join(' • ')}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid md:grid-cols-3 gap-5">
        {(scholarships || []).map((s) => (
          <div key={s.id} className="enterprise-card p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase px-2 py-0.5 rounded-full bg-blue-50 text-blue-700">{s.category}</span>
                <span className="text-lg font-bold text-teal-700">${s.amount.toLocaleString()}</span>
              </div>
              <h3 className="font-bold text-navy-900 mt-2">{s.name}</h3>
              <p className="text-xs text-slate-500 mt-1">{s.description}</p>
              <p className="text-xs text-slate-600 mt-2">Min GPA: <strong>{s.min_gpa.toFixed(1)}</strong> • Deadline: {s.deadline || 'Open'}</p>
            </div>
            <button onClick={() => setApplying(s)} className="btn-primary mt-4 text-xs w-full">
              <Wallet className="h-3.5 w-3.5" /> Apply Now
            </button>
          </div>
        ))}
      </div>

      <div className="enterprise-card p-5">
        <h2 className="text-base font-semibold text-navy-900 mb-3">My Scholarship Applications & Awards</h2>
        {(myApps || []).length === 0 ? (
          <p className="text-sm text-slate-500">You have not applied for any scholarships yet.</p>
        ) : (
          <div className="space-y-2.5">
            {(myApps || []).map((sa) => (
              <div key={sa.id} className="border border-slate-200 rounded-lg p-3 flex items-center justify-between text-sm">
                <div>
                  <div className="font-semibold text-navy-900">{sa.scholarship_name}</div>
                  {sa.award && <p className="text-xs text-teal-700 font-medium">Awarded ${sa.award.awarded_amount.toLocaleString()} ({sa.award.disbursement_term})</p>}
                </div>
                <StatusBadge status={sa.status} />
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal open={Boolean(applying)} title={`Apply: ${applying?.name || ''}`} onClose={() => setApplying(null)}>
        <form onSubmit={submitApplication} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Scholarship Essay</label>
            <textarea required rows={4} className="input-field" value={essay} onChange={(e) => setEssay(e.target.value)} placeholder="Explain why you qualify and how this award supports your goals..." />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Annual Household Income (USD, optional)</label>
            <input type="number" min="0" className="input-field" value={income} onChange={(e) => setIncome(e.target.value)} />
          </div>
          <button type="submit" className="btn-teal w-full">Submit Scholarship Application</button>
        </form>
      </Modal>
    </div>
  );
};
