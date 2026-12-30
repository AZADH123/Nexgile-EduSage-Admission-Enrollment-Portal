import React, { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2, Save } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, PageHeader } from '../../components/UI';
import type { StudentProfile, Transcript } from '../../types';

export const StudentProfilePage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [form, setForm] = useState<Partial<StudentProfile>>({});
  const [saving, setSaving] = useState(false);
  const [course, setCourse] = useState({ institution_name: '', term: 'Fall 2026', course_name: '', course_code: '', credits: '3', grade_letter: 'A' });

  const { data: profile, isLoading } = useQuery({
    queryKey: ['student-me'],
    queryFn: async () => (await api.get<StudentProfile>('/students/me')).data,
  });

  const { data: transcripts } = useQuery({
    queryKey: ['my-transcripts', profile?.id],
    queryFn: async () => (await api.get<Transcript[]>(`/students/${profile!.id}/transcripts`)).data,
    enabled: Boolean(profile?.id),
  });

  useEffect(() => {
    if (profile) setForm(profile);
  }, [profile]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put('/students/me', {
        date_of_birth: form.date_of_birth || null,
        gender: form.gender || null,
        nationality: form.nationality || null,
        address: form.address || null,
        city: form.city || null,
        country: form.country || null,
        guardian_name: form.guardian_name || null,
        guardian_email: form.guardian_email || null,
        guardian_phone: form.guardian_phone || null,
        high_school_name: form.high_school_name || null,
        previous_institution: form.previous_institution || null,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
        test_score_sat: form.test_score_sat ? Number(form.test_score_sat) : null,
        test_score_gre: form.test_score_gre ? Number(form.test_score_gre) : null,
        test_score_toefl: form.test_score_toefl ? Number(form.test_score_toefl) : null,
        first_generation: Boolean(form.first_generation),
        bio: form.bio || null,
      });
      qc.invalidateQueries({ queryKey: ['student-me'] });
      notify('Profile saved successfully!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  const addCourse = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    try {
      await api.post(`/students/${profile.id}/transcripts`, {
        ...course,
        credits: Number(course.credits),
      });
      setCourse({ institution_name: course.institution_name, term: 'Fall 2026', course_name: '', course_code: '', credits: '3', grade_letter: 'A' });
      qc.invalidateQueries({ queryKey: ['my-transcripts', profile.id] });
      qc.invalidateQueries({ queryKey: ['student-me'] });
      notify('Course added and GPA recalculated!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const removeCourse = async (tid: number) => {
    if (!profile) return;
    await api.delete(`/students/${profile.id}/transcripts/${tid}`);
    qc.invalidateQueries({ queryKey: ['my-transcripts', profile.id] });
    qc.invalidateQueries({ queryKey: ['student-me'] });
    notify('Transcript entry removed.', 'info');
  };

  if (isLoading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="My Profile & Transcripts" subtitle={`Calculated GPA: ${profile?.calculated_gpa?.toFixed(2) ?? '—'} • Profile ${profile?.profile_completion_pct || 0}% complete`} />

      <form onSubmit={saveProfile} className="enterprise-card p-6 space-y-4">
        <h2 className="text-base font-semibold text-navy-900">Personal & Academic Details</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Date of Birth</label>
            <input type="date" className="input-field" value={form.date_of_birth || ''} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Nationality</label>
            <input className="input-field" value={form.nationality || ''} onChange={(e) => setForm({ ...form, nationality: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Country</label>
            <input className="input-field" value={form.country || ''} onChange={(e) => setForm({ ...form, country: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">City</label>
            <input className="input-field" value={form.city || ''} onChange={(e) => setForm({ ...form, city: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Previous Institution</label>
            <input className="input-field" value={form.previous_institution || ''} onChange={(e) => setForm({ ...form, previous_institution: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Graduation Year</label>
            <input type="number" className="input-field" value={form.graduation_year || ''} onChange={(e) => setForm({ ...form, graduation_year: Number(e.target.value) })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Guardian Name</label>
            <input className="input-field" value={form.guardian_name || ''} onChange={(e) => setForm({ ...form, guardian_name: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Guardian Email</label>
            <input type="email" className="input-field" value={form.guardian_email || ''} onChange={(e) => setForm({ ...form, guardian_email: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">GRE Score</label>
            <input type="number" min="260" max="340" className="input-field" value={form.test_score_gre || ''} onChange={(e) => setForm({ ...form, test_score_gre: Number(e.target.value) })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">SAT Score</label>
            <input type="number" min="400" max="1600" className="input-field" value={form.test_score_sat || ''} onChange={(e) => setForm({ ...form, test_score_sat: Number(e.target.value) })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">TOEFL Score</label>
            <input type="number" min="0" max="120" className="input-field" value={form.test_score_toefl || ''} onChange={(e) => setForm({ ...form, test_score_toefl: Number(e.target.value) })} />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700 pt-6">
            <input type="checkbox" checked={Boolean(form.first_generation)} onChange={(e) => setForm({ ...form, first_generation: e.target.checked })} />
            First-generation student
          </label>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Short Bio</label>
          <textarea rows={2} className="input-field" value={form.bio || ''} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
        </div>
        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>

      {/* Transcripts & GPA calculator */}
      <div className="enterprise-card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-navy-900">Academic Transcripts & Auto GPA Calculator</h2>
          <span className="text-sm font-bold text-teal-700 bg-teal-50 px-3 py-1 rounded-full">
            GPA: {profile?.calculated_gpa?.toFixed(2) ?? '0.00'} / 4.00
          </span>
        </div>

        <form onSubmit={addCourse} className="grid sm:grid-cols-6 gap-2.5">
          <input required placeholder="Institution" className="input-field sm:col-span-2" value={course.institution_name} onChange={(e) => setCourse({ ...course, institution_name: e.target.value })} />
          <input required placeholder="Course name" className="input-field sm:col-span-2" value={course.course_name} onChange={(e) => setCourse({ ...course, course_name: e.target.value })} />
          <input required type="number" step="0.5" min="0.5" max="12" placeholder="Credits" className="input-field" value={course.credits} onChange={(e) => setCourse({ ...course, credits: e.target.value })} />
          <select className="input-field" value={course.grade_letter} onChange={(e) => setCourse({ ...course, grade_letter: e.target.value })}>
            {['A+', 'A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'C-', 'D', 'F'].map((g) => (
              <option key={g} value={g}>{g}</option>
            ))}
          </select>
          <button type="submit" className="btn-teal sm:col-span-6 justify-center sm:w-fit">
            <Plus className="h-4 w-4" /> Add Course & Recalculate GPA
          </button>
        </form>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200">
                <th className="py-2 pr-4">Course</th>
                <th className="py-2 pr-4">Institution</th>
                <th className="py-2 pr-4">Credits</th>
                <th className="py-2 pr-4">Grade</th>
                <th className="py-2 pr-4">Points</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(transcripts || []).map((t) => (
                <tr key={t.id}>
                  <td className="py-2.5 pr-4 font-medium">{t.course_name}</td>
                  <td className="py-2.5 pr-4 text-slate-600">{t.institution_name}</td>
                  <td className="py-2.5 pr-4">{t.credits}</td>
                  <td className="py-2.5 pr-4 font-semibold">{t.grade_letter}</td>
                  <td className="py-2.5 pr-4">{t.grade_points.toFixed(1)}</td>
                  <td className="py-2.5 text-right">
                    <button onClick={() => removeCourse(t.id)} className="text-slate-400 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
