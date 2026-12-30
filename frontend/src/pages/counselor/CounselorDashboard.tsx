import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Mail, MessageSquare, Send, Users } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatCard, StatusBadge } from '../../components/UI';
import type { AppointmentItem, ChatConversation, CommunicationItem, Lead, PaginatedResponse } from '../../types';

export const CounselorDashboard: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [msgLead, setMsgLead] = useState<Lead | null>(null);
  const [msgBody, setMsgBody] = useState('');
  const [msgSubject, setMsgSubject] = useState('Admissions Follow-Up');
  const [replyText, setReplyText] = useState<Record<number, string>>({});

  const { data: leadsResp, isLoading } = useQuery({
    queryKey: ['counselor-leads'],
    queryFn: async () => (await api.get<PaginatedResponse<Lead>>('/leads?page_size=50')).data,
  });
  const { data: comms } = useQuery({
    queryKey: ['counselor-comms'],
    queryFn: async () => (await api.get<CommunicationItem[]>('/communications')).data,
  });
  const { data: appts } = useQuery({
    queryKey: ['counselor-appts'],
    queryFn: async () => (await api.get<AppointmentItem[]>('/appointments')).data,
  });
  const { data: chats } = useQuery({
    queryKey: ['escalated-chats'],
    queryFn: async () => (await api.get<ChatConversation[]>('/chat/conversations')).data,
  });

  if (isLoading) return <LoadingState />;
  const leads = leadsResp?.items || [];
  const escalated = (chats || []).filter((c) => c.escalated_to_counselor || c.status === 'ESCALATED');

  const updateLeadStatus = async (leadId: number, status: string) => {
    try {
      await api.patch(`/leads/${leadId}`, { status });
      qc.invalidateQueries({ queryKey: ['counselor-leads'] });
      notify('Lead status updated.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!msgLead) return;
    try {
      await api.post('/communications', {
        lead_id: msgLead.id,
        channel: 'EMAIL',
        recipient_email: msgLead.email,
        recipient_type: 'LEAD',
        subject: msgSubject,
        body: msgBody,
      });
      setMsgLead(null);
      setMsgBody('');
      qc.invalidateQueries({ queryKey: ['counselor-comms'] });
      qc.invalidateQueries({ queryKey: ['counselor-leads'] });
      notify('Follow-up email dispatched & logged!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const sendCounselorReply = async (convId: number) => {
    const message = replyText[convId];
    if (!message?.trim()) return;
    try {
      await api.post(`/chat/conversations/${convId}/counselor-reply`, { message, resolve: true });
      setReplyText({ ...replyText, [convId]: '' });
      qc.invalidateQueries({ queryKey: ['escalated-chats'] });
      notify('Counselor reply sent & conversation resolved.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Counselor CRM & Engagement" subtitle="Manage prospective leads, communications, appointments, and escalated AI chats" />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Prospective Leads" value={leads.length} icon={<Users className="h-5 w-5" />} accent="navy" />
        <StatCard label="High-Score (80+)" value={leads.filter((l) => l.lead_score >= 80).length} icon={<Mail className="h-5 w-5" />} accent="teal" />
        <StatCard label="Appointments" value={(appts || []).length} icon={<MessageSquare className="h-5 w-5" />} accent="blue" />
        <StatCard label="Escalated AI Chats" value={escalated.length} icon={<AlertTriangle className="h-5 w-5" />} accent={escalated.length > 0 ? 'rose' : 'teal'} />
      </div>

      <div className="enterprise-card p-5 overflow-x-auto">
        <h2 className="text-base font-semibold text-navy-900 mb-4">Prospective Student Leads</h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200">
              <th className="py-2 pr-4">Lead</th>
              <th className="py-2 pr-4">Source</th>
              <th className="py-2 pr-4">Score</th>
              <th className="py-2 pr-4">Status</th>
              <th className="py-2 text-right">Follow-Up</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {leads.map((l) => (
              <tr key={l.id}>
                <td className="py-2.5 pr-4">
                  <div className="font-medium text-navy-900">{l.first_name} {l.last_name}</div>
                  <div className="text-xs text-slate-500">{l.email} • {l.program_name || 'General'}</div>
                </td>
                <td className="py-2.5 pr-4 text-xs">{l.source}</td>
                <td className="py-2.5 pr-4 font-bold text-teal-700">{l.lead_score.toFixed(0)}/100</td>
                <td className="py-2.5 pr-4">
                  <select className="input-field py-1 text-xs w-32" value={l.status} onChange={(e) => updateLeadStatus(l.id, e.target.value)}>
                    {['NEW', 'CONTACTED', 'QUALIFIED', 'NURTURING', 'APPLIED', 'ENROLLED', 'LOST'].map((st) => <option key={st} value={st}>{st}</option>)}
                  </select>
                </td>
                <td className="py-2.5 text-right">
                  <button onClick={() => setMsgLead(l)} className="btn-secondary text-xs py-1 px-2.5"><Mail className="h-3.5 w-3.5" /> Message</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {escalated.length > 0 && (
        <div className="enterprise-card p-5 space-y-3 border-rose-200">
          <h2 className="text-base font-semibold text-rose-800 flex items-center gap-2"><AlertTriangle className="h-4 w-4" /> Escalated AI Conversations</h2>
          {escalated.map((c) => (
            <div key={c.id} className="rounded-lg bg-rose-50/40 border border-rose-200 p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between"><span className="font-semibold text-navy-900">{c.title}</span><StatusBadge status={c.status} /></div>
              <p className="text-rose-700">{c.escalation_reason}</p>
              <div className="flex gap-2">
                <input className="input-field flex-1" placeholder="Type counselor reply..." value={replyText[c.id] || ''} onChange={(e) => setReplyText({ ...replyText, [c.id]: e.target.value })} />
                <button onClick={() => sendCounselorReply(c.id)} className="btn-teal"><Send className="h-3.5 w-3.5" /> Reply</button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="enterprise-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-navy-900">Recent Communication History</h2>
          {(comms || []).slice(0, 6).map((c) => (
            <div key={c.id} className="text-xs border-b border-slate-100 pb-2 last:border-0">
              <div className="font-semibold text-slate-800">{c.subject} ({c.channel})</div>
              <p className="text-slate-500 truncate">{c.body}</p>
            </div>
          ))}
        </div>
        <div className="enterprise-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-navy-900">Scheduled Appointments</h2>
          {(appts || []).slice(0, 6).map((a) => (
            <div key={a.id} className="text-xs flex items-center justify-between border-b border-slate-100 pb-2 last:border-0">
              <div><div className="font-semibold">{a.title}</div><div className="text-slate-500">{new Date(a.scheduled_at).toLocaleString()}</div></div>
              <StatusBadge status={a.status} />
            </div>
          ))}
        </div>
      </div>

      <Modal open={Boolean(msgLead)} title={`Send Email — ${msgLead?.first_name || ''} ${msgLead?.last_name || ''}`} onClose={() => setMsgLead(null)}>
        <form onSubmit={sendMessage} className="space-y-3">
          <input required className="input-field" value={msgSubject} onChange={(e) => setMsgSubject(e.target.value)} />
          <textarea required rows={4} className="input-field" value={msgBody} onChange={(e) => setMsgBody(e.target.value)} placeholder="Write your personalized follow-up..." />
          <button type="submit" className="btn-primary w-full">Dispatch & Log Message</button>
        </form>
      </Modal>
    </div>
  );
};
