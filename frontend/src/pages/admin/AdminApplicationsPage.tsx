import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle, Gavel, Search, UserPlus } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatusBadge } from '../../components/UI';
import type { Application, DocumentItem, EnrollmentRecord, PaginatedResponse, ReviewerProfile } from '../../types';

export const AdminApplicationsPage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [tab, setTab] = useState<'apps' | 'docs' | 'enrollments'>('apps');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [assignApp, setAssignApp] = useState<Application | null>(null);
  const [selectedReviewerId, setSelectedReviewerId] = useState('');
  const [decideApp, setDecideApp] = useState<Application | null>(null);
  const [decision, setDecision] = useState<'ACCEPTED' | 'REJECTED' | 'WAITLISTED'>('ACCEPTED');
  const [rationale, setRationale] = useState('');
  const [humanApproved, setHumanApproved] = useState(true);

  const { data: appsResp, isLoading } = useQuery({
    queryKey: ['admin-apps', search, statusFilter],
    queryFn: async () => {
      const params = new URLSearchParams({ page_size: '50' });
      if (search) params.set('search', search);
      if (statusFilter) params.set('status', statusFilter);
      return (await api.get<PaginatedResponse<Application>>(`/applications?${params}`)).data;
    },
  });
  const { data: reviewers } = useQuery({
    queryKey: ['reviewers'],
    queryFn: async () => (await api.get<ReviewerProfile[]>('/reviews/reviewers')).data,
  });
  const { data: documents } = useQuery({
    queryKey: ['admin-docs'],
    queryFn: async () => (await api.get<DocumentItem[]>('/documents')).data,
    enabled: tab === 'docs',
  });
  const { data: enrollments } = useQuery({
    queryKey: ['admin-enrollments'],
    queryFn: async () => (await api.get<EnrollmentRecord[]>('/enrollments')).data,
    enabled: tab === 'enrollments',
  });

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignApp) return;
    try {
      await api.post('/reviews/assignments', { application_id: assignApp.id, reviewer_id: Number(selectedReviewerId) });
      setAssignApp(null);
      qc.invalidateQueries({ queryKey: ['admin-apps'] });
      notify('Reviewer assigned successfully!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const handleDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!decideApp) return;
    try {
      await api.post('/admissions/decisions', {
        application_id: decideApp.id,
        decision,
        human_approved: humanApproved,
        rationale,
      });
      setDecideApp(null);
      setRationale('');
      qc.invalidateQueries({ queryKey: ['admin-apps'] });
      notify(`Human-approved ${decision} decision recorded & admission letter generated.`, 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const verifyDoc = async (docId: number, status: 'VERIFIED' | 'REJECTED') => {
    try {
      await api.post(`/documents/${docId}/verify`, { status, notes: `Marked ${status} by Admissions Officer.` });
      qc.invalidateQueries({ queryKey: ['admin-docs'] });
      notify(`Document ${status.toLowerCase()}.`, 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Applications, Verification & Decisions" subtitle="Manage applicant dossiers, reviewer assignments, documents, and human-approved decisions" />

      <div className="flex gap-2 border-b border-slate-200">
        {([['apps', 'Applications Queue'], ['docs', 'Document Verification'], ['enrollments', 'Enrollments & Deposits']] as const).map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition ${
              tab === key ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'apps' && (
        <div className="enterprise-card p-5 space-y-4">
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
              <input className="input-field pl-9" placeholder="Search by applicant name, email, or application #..." value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
            <select className="input-field sm:w-56" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              {['DRAFT', 'SUBMITTED', 'DOCUMENT_VERIFICATION', 'UNDER_REVIEW', 'COMMITTEE_REVIEW', 'DECISION_PENDING', 'ACCEPTED', 'REJECTED', 'WAITLISTED', 'ENROLLED'].map((st) => (
                <option key={st} value={st}>{st.replace(/_/g, ' ')}</option>
              ))}
            </select>
          </div>

          {isLoading ? <LoadingState /> : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200">
                    <th className="py-2.5 pr-4">Application</th>
                    <th className="py-2.5 pr-4">Applicant</th>
                    <th className="py-2.5 pr-4">Program</th>
                    <th className="py-2.5 pr-4">GPA</th>
                    <th className="py-2.5 pr-4">Status</th>
                    <th className="py-2.5 pr-4">Fee</th>
                    <th className="py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(appsResp?.items || []).map((a) => (
                    <tr key={a.id} className="hover:bg-slate-50">
                      <td className="py-3 pr-4 font-mono text-xs">{a.application_number}</td>
                      <td className="py-3 pr-4">
                        <div className="font-medium text-navy-900">{a.student_name}</div>
                        <div className="text-xs text-slate-500">{a.student_email}</div>
                      </td>
                      <td className="py-3 pr-4 text-xs">{a.program_name}</td>
                      <td className="py-3 pr-4 font-semibold">{a.gpa_snapshot?.toFixed(2) ?? '—'}</td>
                      <td className="py-3 pr-4"><StatusBadge status={a.status} /></td>
                      <td className="py-3 pr-4"><StatusBadge status={a.fee_status} /></td>
                      <td className="py-3 text-right space-x-2 whitespace-nowrap">
                        <button onClick={() => setAssignApp(a)} className="btn-secondary text-xs py-1 px-2.5">
                          <UserPlus className="h-3.5 w-3.5" /> Assign
                        </button>
                        {a.status !== 'DRAFT' && (
                          <button onClick={() => setDecideApp(a)} className="btn-teal text-xs py-1 px-2.5">
                            <Gavel className="h-3.5 w-3.5" /> Decide
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'docs' && (
        <div className="enterprise-card p-5 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200">
                <th className="py-2 pr-4">File</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">App ID</th>
                <th className="py-2 pr-4">OCR Snippet</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(documents || []).map((d) => (
                <tr key={d.id}>
                  <td className="py-2.5 pr-4 font-medium">{d.original_filename}</td>
                  <td className="py-2.5 pr-4 text-xs">{d.document_type}</td>
                  <td className="py-2.5 pr-4 text-xs">#{d.application_id}</td>
                  <td className="py-2.5 pr-4 text-xs text-slate-500 max-w-xs truncate">{d.ocr_extracted_text}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={d.verification_status} /></td>
                  <td className="py-2.5 text-right space-x-2">
                    <button onClick={() => verifyDoc(d.id, 'VERIFIED')} className="btn-teal text-xs py-1 px-2.5"><CheckCircle className="h-3.5 w-3.5" /> Verify</button>
                    <button onClick={() => verifyDoc(d.id, 'REJECTED')} className="btn-secondary text-xs py-1 px-2.5">Reject</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'enrollments' && (
        <div className="enterprise-card p-5 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200">
                <th className="py-2 pr-4">Enrollment #</th>
                <th className="py-2 pr-4">Student</th>
                <th className="py-2 pr-4">Program</th>
                <th className="py-2 pr-4">Deposit</th>
                <th className="py-2 pr-4">Tuition Net</th>
                <th className="py-2 pr-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(enrollments || []).map((e) => (
                <tr key={e.id}>
                  <td className="py-2.5 pr-4 font-mono text-xs">{e.enrollment_number}</td>
                  <td className="py-2.5 pr-4 font-medium">{e.student_name}</td>
                  <td className="py-2.5 pr-4 text-xs">{e.program_name}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={e.deposit_status} /></td>
                  <td className="py-2.5 pr-4 font-semibold">${e.net_tuition_due.toLocaleString()}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={e.registration_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={Boolean(assignApp)} title={`Assign Reviewer — ${assignApp?.application_number || ''}`} onClose={() => setAssignApp(null)} maxWidth="max-w-md">
        <form onSubmit={handleAssign} className="space-y-4">
          <select required className="input-field" value={selectedReviewerId} onChange={(e) => setSelectedReviewerId(e.target.value)}>
            <option value="">Select faculty reviewer...</option>
            {(reviewers || []).map((r) => (
              <option key={r.id} value={r.id}>{r.full_name} — {r.title} ({r.active_assignments} active)</option>
            ))}
          </select>
          <button type="submit" className="btn-primary w-full">Assign Application</button>
        </form>
      </Modal>

      <Modal open={Boolean(decideApp)} title={`Record Admission Decision — ${decideApp?.application_number || ''}`} onClose={() => setDecideApp(null)} maxWidth="max-w-lg">
        <form onSubmit={handleDecision} className="space-y-4">
          <select className="input-field" value={decision} onChange={(e) => setDecision(e.target.value as 'ACCEPTED' | 'REJECTED' | 'WAITLISTED')}>
            <option value="ACCEPTED">ACCEPTED (Generate Offer Letter)</option>
            <option value="WAITLISTED">WAITLISTED</option>
            <option value="REJECTED">REJECTED</option>
          </select>
          <textarea required rows={3} className="input-field" placeholder="Committee rationale & notes..." value={rationale} onChange={(e) => setRationale(e.target.value)} />
          <label className="flex items-start gap-2 text-xs text-slate-700 bg-amber-50 border border-amber-200 p-3 rounded-lg">
            <input type="checkbox" checked={humanApproved} onChange={(e) => setHumanApproved(e.target.checked)} className="mt-0.5" />
            <span>I confirm this final admission decision has been reviewed and approved by an authorized human decision-maker.</span>
          </label>
          <button type="submit" disabled={!humanApproved} className="btn-teal w-full">Release Decision & Letter</button>
        </form>
      </Modal>
    </div>
  );
};
