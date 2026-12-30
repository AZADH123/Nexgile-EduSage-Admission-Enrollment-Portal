import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { CreditCard, FileText, Plus, Send, Upload, CheckCircle2 } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatusBadge } from '../../components/UI';
import type {
  AdmissionCycle,
  AdmissionDecision,
  Application,
  DocumentItem,
  EnrollmentRecord,
  PaginatedResponse,
  Program,
} from '../../types';

export const StudentApplicationsPage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [newOpen, setNewOpen] = useState(false);
  const [selectedApp, setSelectedApp] = useState<Application | null>(null);
  const [programId, setProgramId] = useState('');
  const [cycleId, setCycleId] = useState('');
  const [statement, setStatement] = useState('');
  const [dynAnswers, setDynAnswers] = useState<Record<string, string>>({});
  const [docType, setDocType] = useState('TRANSCRIPT');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [appealReason, setAppealReason] = useState('');

  const { data: apps, isLoading } = useQuery({
    queryKey: ['my-applications'],
    queryFn: async () => (await api.get<PaginatedResponse<Application>>('/applications?page_size=50')).data.items,
  });
  const { data: programs } = useQuery({
    queryKey: ['programs'],
    queryFn: async () => (await api.get<PaginatedResponse<Program>>('/programs?page_size=50')).data.items,
  });
  const { data: cycles } = useQuery({
    queryKey: ['cycles'],
    queryFn: async () => (await api.get<AdmissionCycle[]>('/institutions/cycles')).data,
  });
  const { data: docs } = useQuery({
    queryKey: ['app-docs', selectedApp?.id],
    queryFn: async () => (await api.get<DocumentItem[]>(`/documents?application_id=${selectedApp!.id}`)).data,
    enabled: Boolean(selectedApp?.id),
  });
  const { data: decisions } = useQuery({
    queryKey: ['my-decisions'],
    queryFn: async () => (await api.get<AdmissionDecision[]>('/admissions/decisions')).data,
  });
  const { data: enrollments } = useQuery({
    queryKey: ['my-enrollments'],
    queryFn: async () => (await api.get<EnrollmentRecord[]>('/enrollments')).data,
  });

  const chosenProgram = (programs || []).find((p) => String(p.id) === programId);

  const createDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const answers = (chosenProgram?.dynamic_form_schema || []).map((f) => ({
        field_key: f.key,
        field_label: f.label,
        answer_value: dynAnswers[f.key] || '',
      }));
      const { data } = await api.post<Application>('/applications', {
        program_id: Number(programId),
        cycle_id: Number(cycleId),
        personal_statement: statement,
        answers,
      });
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      setNewOpen(false);
      setSelectedApp(data);
      setStatement('');
      setDynAnswers({});
      notify('Application draft created! Upload documents and submit when ready.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const handleSubmitApp = async (appId: number) => {
    try {
      await api.post(`/applications/${appId}/submit`);
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      notify('Application submitted for review!', 'success');
      setSelectedApp(null);
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const handlePayFee = async (appId: number) => {
    try {
      await api.post(`/applications/${appId}/fee`, { fee_status: 'PAID' });
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      notify('Application fee marked as paid.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const handleUploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedApp || !uploadFile) return;
    const fd = new FormData();
    fd.append('application_id', String(selectedApp.id));
    fd.append('document_type', docType);
    fd.append('file', uploadFile);
    try {
      await api.post('/documents/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      setUploadFile(null);
      qc.invalidateQueries({ queryKey: ['app-docs', selectedApp.id] });
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      notify('Document uploaded and OCR-processed!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const respondOffer = async (decisionId: number, accept: boolean) => {
    try {
      await api.post(`/admissions/decisions/${decisionId}/respond`, { accept });
      qc.invalidateQueries({ queryKey: ['my-decisions'] });
      qc.invalidateQueries({ queryKey: ['my-enrollments'] });
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      notify(accept ? 'Offer accepted! Please pay your enrollment deposit below.' : 'Offer declined.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const payDeposit = async (enrId: number) => {
    try {
      await api.patch(`/enrollments/${enrId}`, { deposit_status: 'PAID' });
      qc.invalidateQueries({ queryKey: ['my-enrollments'] });
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      notify('Deposit paid! You are now officially ENROLLED.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const submitAppeal = async (appId: number) => {
    try {
      await api.post('/admissions/appeals', { application_id: appId, reason: appealReason });
      setAppealReason('');
      notify('Appeal submitted for committee review.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  if (isLoading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Applications & Documents"
        subtitle="Create drafts, complete program-specific forms, upload documents, and accept offers"
        action={
          <button onClick={() => setNewOpen(true)} className="btn-teal">
            <Plus className="h-4 w-4" /> New Application
          </button>
        }
      />

      <div className="grid gap-4">
        {(apps || []).map((a) => {
          const dec = (decisions || []).find((d) => d.application_id === a.id);
          const enr = (enrollments || []).find((e) => e.application_id === a.id);
          return (
            <div key={a.id} className="enterprise-card p-5 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-navy-900">{a.program_name}</h3>
                    <StatusBadge status={a.status} />
                    <StatusBadge status={a.fee_status} />
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    {a.application_number} • {a.cycle_name} • GPA Snapshot: {a.gpa_snapshot ?? '—'} • {a.document_count} document(s)
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button onClick={() => setSelectedApp(a)} className="btn-secondary text-xs py-1.5 px-3">
                    <FileText className="h-3.5 w-3.5" /> Documents & Details
                  </button>
                  {a.fee_status === 'UNPAID' && a.status !== 'WITHDRAWN' && (
                    <button onClick={() => handlePayFee(a.id)} className="btn-secondary text-xs py-1.5 px-3">
                      <CreditCard className="h-3.5 w-3.5" /> Pay App Fee
                    </button>
                  )}
                  {a.status === 'DRAFT' && (
                    <button onClick={() => handleSubmitApp(a.id)} className="btn-teal text-xs py-1.5 px-3">
                      <Send className="h-3.5 w-3.5" /> Submit
                    </button>
                  )}
                </div>
              </div>

              {a.missing_documents.length > 0 && (
                <div className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-800">
                  Missing required documents: <strong>{a.missing_documents.join(', ')}</strong>
                </div>
              )}

              {dec && (
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-navy-900">Official Admission Decision</span>
                    <StatusBadge status={dec.decision} />
                  </div>
                  {dec.admission_letter_content && (
                    <pre className="whitespace-pre-wrap text-xs font-sans text-slate-700 bg-white border border-slate-200 rounded-lg p-3">
                      {dec.admission_letter_content}
                    </pre>
                  )}
                  {dec.decision === 'ACCEPTED' && dec.offer_accepted === null && (
                    <div className="flex gap-2 pt-1">
                      <button onClick={() => respondOffer(dec.id, true)} className="btn-teal text-xs">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Accept Offer
                      </button>
                      <button onClick={() => respondOffer(dec.id, false)} className="btn-secondary text-xs">Decline</button>
                    </div>
                  )}
                  {(dec.decision === 'REJECTED' || dec.decision === 'WAITLISTED') && (
                    <div className="flex gap-2 pt-2">
                      <input value={appealReason} onChange={(e) => setAppealReason(e.target.value)} placeholder="Submit formal appeal reason (10+ chars)..." className="input-field flex-1 text-xs" />
                      <button onClick={() => submitAppeal(a.id)} className="btn-secondary text-xs">File Appeal</button>
                    </div>
                  )}
                </div>
              )}

              {enr && (
                <div className="rounded-lg bg-teal-50 border border-teal-200 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div className="text-xs space-y-0.5">
                    <p className="font-semibold text-teal-900">Enrollment #{enr.enrollment_number} • {enr.registration_status}</p>
                    <p className="text-teal-800">Deposit: ${enr.deposit_amount} ({enr.deposit_status}) • Net Tuition Due: ${enr.net_tuition_due.toLocaleString()}</p>
                  </div>
                  {enr.deposit_status === 'PENDING' && (
                    <button onClick={() => payDeposit(enr.id)} className="btn-teal text-xs">
                      Pay Enrollment Deposit (${enr.deposit_amount})
                    </button>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* New Application Modal with Dynamic Form */}
      <Modal open={newOpen} title="Start New Program Application" onClose={() => setNewOpen(false)}>
        <form onSubmit={createDraft} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Program</label>
              <select required className="input-field" value={programId} onChange={(e) => setProgramId(e.target.value)}>
                <option value="">Choose program...</option>
                {(programs || []).map((p) => (
                  <option key={p.id} value={p.id}>{p.name} ({p.degree_level})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Admission Cycle</label>
              <select required className="input-field" value={cycleId} onChange={(e) => setCycleId(e.target.value)}>
                <option value="">Choose intake...</option>
                {(cycles || []).map((c) => (
                  <option key={c.id} value={c.id}>{c.name} (Due {c.application_deadline})</option>
                ))}
              </select>
            </div>
          </div>

          {chosenProgram && chosenProgram.dynamic_form_schema.length > 0 && (
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-3">
              <p className="text-xs font-semibold text-navy-900">Program-Specific Questions ({chosenProgram.code})</p>
              {chosenProgram.dynamic_form_schema.map((f) => (
                <div key={f.key}>
                  <label className="block text-xs font-medium text-slate-600 mb-1">{f.label}{f.required ? ' *' : ''}</label>
                  {f.type === 'select' ? (
                    <select required={f.required} className="input-field" value={dynAnswers[f.key] || ''} onChange={(e) => setDynAnswers({ ...dynAnswers, [f.key]: e.target.value })}>
                      <option value="">Select...</option>
                      {(f.options || []).map((opt) => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                  ) : (
                    <input required={f.required} type={f.type === 'number' ? 'number' : 'text'} placeholder={f.placeholder} className="input-field" value={dynAnswers[f.key] || ''} onChange={(e) => setDynAnswers({ ...dynAnswers, [f.key]: e.target.value })} />
                  )}
                </div>
              ))}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Personal Statement / Statement of Purpose</label>
            <textarea required rows={4} minLength={20} className="input-field" placeholder="Describe your academic goals, background, and why this program fits you..." value={statement} onChange={(e) => setStatement(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setNewOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Save Application Draft</button>
          </div>
        </form>
      </Modal>

      {/* Documents Modal */}
      <Modal open={Boolean(selectedApp)} title={`Documents — ${selectedApp?.application_number || ''}`} onClose={() => setSelectedApp(null)}>
        {selectedApp && (
          <div className="space-y-5">
            <form onSubmit={handleUploadDoc} className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-3">
              <p className="text-xs font-semibold text-navy-900">Upload New Document (persisted on disk + OCR)</p>
              <div className="grid sm:grid-cols-2 gap-3">
                <select className="input-field" value={docType} onChange={(e) => setDocType(e.target.value)}>
                  {['TRANSCRIPT', 'STATEMENT_OF_PURPOSE', 'RECOMMENDATION_LETTER', 'RESUME', 'IDENTITY_PROOF', 'CERTIFICATE', 'TEST_SCORE'].map((dt) => (
                    <option key={dt} value={dt}>{dt.replace(/_/g, ' ')}</option>
                  ))}
                </select>
                <input type="file" required onChange={(e) => setUploadFile(e.target.files?.[0] || null)} className="text-xs pt-1.5" />
              </div>
              <button type="submit" className="btn-teal text-xs">
                <Upload className="h-3.5 w-3.5" /> Upload & Extract Text
              </button>
            </form>

            <div className="space-y-2.5">
              {(docs || []).length === 0 ? (
                <p className="text-xs text-slate-500 text-center py-4">No documents uploaded yet.</p>
              ) : (
                (docs || []).map((d) => (
                  <div key={d.id} className="border border-slate-200 rounded-lg p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-800">{d.original_filename} ({d.document_type})</span>
                      <StatusBadge status={d.verification_status} />
                    </div>
                    {d.ocr_extracted_text && <p className="text-slate-500 bg-slate-50 p-2 rounded">OCR: {d.ocr_extracted_text}</p>}
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
