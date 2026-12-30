import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, ClipboardCheck, Clock } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatCard, StatusBadge } from '../../components/UI';
import type { ReviewAssignment, Rubric } from '../../types';

export const ReviewerDashboard: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [evaluating, setEvaluating] = useState<ReviewAssignment | null>(null);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [recommendation, setRecommendation] = useState<'STRONG_ADMIT' | 'ADMIT' | 'WAITLIST' | 'DENY'>('ADMIT');
  const [comment, setComment] = useState('');
  const [coiText, setCoiText] = useState('');

  const { data: assignments, isLoading } = useQuery({
    queryKey: ['review-assignments'],
    queryFn: async () => (await api.get<ReviewAssignment[]>('/reviews/assignments')).data,
  });
  const { data: rubrics } = useQuery({
    queryKey: ['rubrics'],
    queryFn: async () => (await api.get<Rubric[]>('/reviews/rubrics')).data,
  });

  if (isLoading) return <LoadingState />;
  const items = assignments || [];
  const pending = items.filter((a) => a.status !== 'COMPLETED' && a.status !== 'RECUSED').length;
  const completed = items.filter((a) => a.status === 'COMPLETED').length;
  const activeRubric = rubrics?.[0];

  const openEval = (ra: ReviewAssignment) => {
    setEvaluating(ra);
    const init: Record<string, number> = {};
    (activeRubric?.criteria || []).forEach((c) => { init[c.key] = 8; });
    setScores(init);
    setComment('');
  };

  const submitEvaluation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!evaluating || !activeRubric) return;
    try {
      await api.post('/reviews/submit', {
        assignment_id: evaluating.id,
        recommendation,
        comment,
        scores: activeRubric.criteria.map((c) => ({
          criterion_key: c.key,
          criterion_label: c.label,
          score: Number(scores[c.key] ?? 0),
          max_score: c.max_score,
          weight: c.weight,
        })),
      });
      await api.post('/reviews/committee-votes', {
        application_id: evaluating.application_id,
        vote: recommendation,
        rationale: comment,
      });
      setEvaluating(null);
      qc.invalidateQueries({ queryKey: ['review-assignments'] });
      notify('Evaluation & committee vote submitted!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const declareCoi = async (id: number) => {
    try {
      await api.post(`/reviews/assignments/${id}/coi`, { conflict_of_interest_declared: true, coi_details: coiText || 'Recused due to conflict of interest.' });
      setEvaluating(null);
      qc.invalidateQueries({ queryKey: ['review-assignments'] });
      notify('Conflict of interest recorded. Assignment recused.', 'info');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Faculty Reviewer Workspace" subtitle="Evaluate assigned dossiers using weighted rubrics, COI declarations, and committee voting" />

      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Assigned Total" value={items.length} icon={<ClipboardCheck className="h-5 w-5" />} accent="navy" />
        <StatCard label="Pending Reviews" value={pending} icon={<Clock className="h-5 w-5" />} accent="amber" />
        <StatCard label="Completed Reviews" value={completed} icon={<CheckCircle2 className="h-5 w-5" />} accent="teal" />
      </div>

      <div className="grid gap-4">
        {items.map((ra) => (
          <div key={ra.id} className="enterprise-card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-navy-900">{ra.student_name} — {ra.program_name}</h3>
                <StatusBadge status={ra.status} />
              </div>
              <p className="text-xs text-slate-500 mt-1">
                {ra.application_number} • GPA: <strong>{ra.student_gpa?.toFixed(2) ?? '—'}</strong>
                {ra.weighted_total_score != null && <> • Score: <strong className="text-teal-700">{ra.weighted_total_score}%</strong></>}
                {ra.recommendation && <> • Rec: <strong>{ra.recommendation}</strong></>}
              </p>
            </div>
            {ra.status !== 'RECUSED' && (
              <button onClick={() => openEval(ra)} className="btn-teal text-xs">
                {ra.status === 'COMPLETED' ? 'Update Review' : 'Evaluate Application'}
              </button>
            )}
          </div>
        ))}
      </div>

      <Modal open={Boolean(evaluating)} title={`Rubric Evaluation — ${evaluating?.application_number || ''}`} onClose={() => setEvaluating(null)}>
        {evaluating && activeRubric && (
          <form onSubmit={submitEvaluation} className="space-y-4">
            <div className="space-y-3">
              {activeRubric.criteria.map((c) => (
                <div key={c.key} className="flex items-center justify-between gap-4 border-b border-slate-100 pb-2">
                  <div>
                    <div className="text-sm font-medium text-slate-800">{c.label}</div>
                    <div className="text-[11px] text-slate-500">Weight: {c.weight}% • Max: {c.max_score}</div>
                  </div>
                  <input
                    type="number"
                    min="0"
                    max={c.max_score}
                    step="0.5"
                    className="input-field w-24 text-center"
                    value={scores[c.key] ?? 0}
                    onChange={(e) => setScores({ ...scores, [c.key]: Number(e.target.value) })}
                  />
                </div>
              ))}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Committee Recommendation</label>
              <select className="input-field" value={recommendation} onChange={(e) => setRecommendation(e.target.value as 'STRONG_ADMIT' | 'ADMIT' | 'WAITLIST' | 'DENY')}>
                <option value="STRONG_ADMIT">Strong Admit</option>
                <option value="ADMIT">Admit</option>
                <option value="WAITLIST">Waitlist</option>
                <option value="DENY">Deny</option>
              </select>
            </div>
            <textarea required rows={3} className="input-field" placeholder="Evaluation notes & faculty recommendation..." value={comment} onChange={(e) => setComment(e.target.value)} />
            <button type="submit" className="btn-primary w-full">Submit Weighted Review & Vote</button>

            <div className="pt-3 border-t border-slate-200 space-y-2">
              <p className="text-xs font-semibold text-amber-800 flex items-center gap-1"><AlertTriangle className="h-3.5 w-3.5" /> Conflict of Interest Declaration</p>
              <div className="flex gap-2">
                <input className="input-field flex-1 text-xs" placeholder="Optional reason for recusal..." value={coiText} onChange={(e) => setCoiText(e.target.value)} />
                <button type="button" onClick={() => declareCoi(evaluating.id)} className="btn-danger text-xs">Recuse</button>
              </div>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};
