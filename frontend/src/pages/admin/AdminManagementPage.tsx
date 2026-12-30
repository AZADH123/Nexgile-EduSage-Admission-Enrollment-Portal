import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { PageHeader } from '../../components/UI';
import type { Department, PaginatedResponse, Program, User } from '../../types';

export const AdminManagementPage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [tab, setTab] = useState<'programs' | 'users' | 'rag'>('programs');
  const [progForm, setProgForm] = useState({ department_id: '', name: '', code: '', degree_level: 'Graduate', tuition_fee: '35000', min_gpa: '3.0', description: '' });
  const [kbForm, setKbForm] = useState({ title: '', category: 'FAQ', source_reference: 'handbook://admissions/new', content: '' });

  const { data: programs } = useQuery({
    queryKey: ['mgmt-programs'],
    queryFn: async () => (await api.get<PaginatedResponse<Program>>('/programs?page_size=50')).data.items,
  });
  const { data: departments } = useQuery({
    queryKey: ['departments'],
    queryFn: async () => (await api.get<Department[]>('/institutions/departments')).data,
  });
  const { data: users } = useQuery({
    queryKey: ['mgmt-users'],
    queryFn: async () => (await api.get<PaginatedResponse<User>>('/users?page_size=50')).data.items,
    enabled: tab === 'users',
  });
  const { data: kbDocs } = useQuery({
    queryKey: ['kb-docs'],
    queryFn: async () => (await api.get<Array<{ id: number; title: string; category: string; content: string; source_reference: string }>>('/chat/knowledge')).data,
    enabled: tab === 'rag',
  });

  const createProgram = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/programs', {
        ...progForm,
        department_id: Number(progForm.department_id),
        tuition_fee: Number(progForm.tuition_fee),
        min_gpa: Number(progForm.min_gpa),
      });
      qc.invalidateQueries({ queryKey: ['mgmt-programs'] });
      setProgForm({ department_id: '', name: '', code: '', degree_level: 'Graduate', tuition_fee: '35000', min_gpa: '3.0', description: '' });
      notify('Program created!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const addKnowledge = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/chat/knowledge', { ...kbForm, tags: [kbForm.category.toLowerCase()] });
      qc.invalidateQueries({ queryKey: ['kb-docs'] });
      setKbForm({ title: '', category: 'FAQ', source_reference: 'handbook://admissions/new', content: '' });
      notify('RAG knowledge document added!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Programs, Users & RAG Knowledge Base" subtitle="Configure academic catalog, inspect RBAC accounts, and curate AI assistant sources" />
      <div className="flex gap-2 border-b border-slate-200">
        {([['programs', 'Programs'], ['users', 'Users & Roles'], ['rag', 'AI Knowledge Base']] as const).map(([k, l]) => (
          <button key={k} onClick={() => setTab(k)} className={`px-4 py-2.5 text-sm font-medium border-b-2 ${tab === k ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500'}`}>{l}</button>
        ))}
      </div>

      {tab === 'programs' && (
        <div className="space-y-5">
          <form onSubmit={createProgram} className="enterprise-card p-5 grid sm:grid-cols-3 gap-3">
            <select required className="input-field" value={progForm.department_id} onChange={(e) => setProgForm({ ...progForm, department_id: e.target.value })}>
              <option value="">Department...</option>
              {(departments || []).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
            <input required className="input-field" placeholder="Program name" value={progForm.name} onChange={(e) => setProgForm({ ...progForm, name: e.target.value })} />
            <input required className="input-field" placeholder="Code (e.g. MS-DS)" value={progForm.code} onChange={(e) => setProgForm({ ...progForm, code: e.target.value })} />
            <select className="input-field" value={progForm.degree_level} onChange={(e) => setProgForm({ ...progForm, degree_level: e.target.value })}>
              {['Undergraduate', 'Graduate', 'Doctorate', 'Certificate'].map((lv) => <option key={lv} value={lv}>{lv}</option>)}
            </select>
            <input type="number" className="input-field" placeholder="Tuition USD" value={progForm.tuition_fee} onChange={(e) => setProgForm({ ...progForm, tuition_fee: e.target.value })} />
            <input type="number" step="0.1" max="4" className="input-field" placeholder="Min GPA" value={progForm.min_gpa} onChange={(e) => setProgForm({ ...progForm, min_gpa: e.target.value })} />
            <input className="input-field sm:col-span-2" placeholder="Description" value={progForm.description} onChange={(e) => setProgForm({ ...progForm, description: e.target.value })} />
            <button type="submit" className="btn-teal"><Plus className="h-4 w-4" /> Add Program</button>
          </form>
          <div className="enterprise-card p-5 overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-slate-500 border-b"><th className="py-2">Code</th><th>Name</th><th>Level</th><th>Min GPA</th><th>Tuition</th><th>Apps</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {(programs || []).map((p) => (
                  <tr key={p.id}><td className="py-2.5 font-mono text-xs">{p.code}</td><td className="font-medium">{p.name}</td><td>{p.degree_level}</td><td>{p.min_gpa}</td><td>${p.tuition_fee.toLocaleString()}</td><td>{p.application_count}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="enterprise-card p-5 overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs uppercase text-slate-500 border-b"><th className="py-2">Name</th><th>Email</th><th>Roles</th><th>Status</th></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {(users || []).map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 font-medium">{u.full_name}</td>
                  <td className="text-slate-600">{u.email}</td>
                  <td className="text-xs">{u.roles.join(', ')}</td>
                  <td className="text-xs">{u.is_active ? 'Active' : 'Inactive'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'rag' && (
        <div className="space-y-5">
          <form onSubmit={addKnowledge} className="enterprise-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-navy-900">Add Institutional RAG Document</h3>
            <div className="grid sm:grid-cols-3 gap-3">
              <input required className="input-field" placeholder="Document title" value={kbForm.title} onChange={(e) => setKbForm({ ...kbForm, title: e.target.value })} />
              <select className="input-field" value={kbForm.category} onChange={(e) => setKbForm({ ...kbForm, category: e.target.value })}>
                {['FAQ', 'PROGRAM', 'ELIGIBILITY', 'SCHOLARSHIP', 'DEADLINE', 'DOCUMENT'].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <input required className="input-field" placeholder="Source reference" value={kbForm.source_reference} onChange={(e) => setKbForm({ ...kbForm, source_reference: e.target.value })} />
            </div>
            <textarea required rows={3} className="input-field" placeholder="Authoritative institutional guidance indexed by RAG chatbot..." value={kbForm.content} onChange={(e) => setKbForm({ ...kbForm, content: e.target.value })} />
            <button type="submit" className="btn-teal text-xs"><Plus className="h-4 w-4" /> Index Document</button>
          </form>
          <div className="grid md:grid-cols-2 gap-4">
            {(kbDocs || []).map((d) => (
              <div key={d.id} className="enterprise-card p-4 text-xs space-y-1.5">
                <span className="font-semibold text-teal-700 bg-teal-50 px-2 py-0.5 rounded-full">{d.category}</span>
                <h4 className="font-bold text-navy-900 text-sm">{d.title}</h4>
                <p className="text-slate-600">{d.content}</p>
                <p className="text-slate-400 font-mono text-[10px]">{d.source_reference}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
