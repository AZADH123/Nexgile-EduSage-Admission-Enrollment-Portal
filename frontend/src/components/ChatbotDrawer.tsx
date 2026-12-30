import React, { useEffect, useRef, useState } from 'react';
import { Bot, Send, X, BookOpen, AlertTriangle, Sparkles } from 'lucide-react';
import { api, getApiErrorMessage } from '../api/client';
import type { ChatMessageItem } from '../types';

const SUGGESTIONS = [
  'What are the Fall 2027 deadlines?',
  'Which scholarships am I eligible for?',
  'What documents are required for M.S. in AI?',
  'What is my application status?',
];

export const ChatbotDrawer: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setSending(true);
    setInput('');
    const optimisticUser: ChatMessageItem = {
      id: Date.now(),
      conversation_id: conversationId || 0,
      sender_role: 'user',
      content: trimmed,
      sources: [],
      escalated: false,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    try {
      const { data } = await api.post<ChatMessageItem>('/chat/ask', {
        conversation_id: conversationId,
        message: trimmed,
      });
      setConversationId(data.conversation_id);
      setMessages((prev) => [...prev, data]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          conversation_id: conversationId || 0,
          sender_role: 'assistant',
          content: `Sorry, I encountered an error: ${getApiErrorMessage(err)}`,
          sources: [],
          escalated: false,
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-[420px] bg-white shadow-2xl border-l border-slate-200 flex flex-col">
      <div className="bg-navy-900 text-white px-5 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-teal-600/90 flex items-center justify-center">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-semibold text-sm leading-tight">EduSage AI Assistant</h3>
            <p className="text-[11px] text-slate-300">RAG-grounded admissions guidance</p>
          </div>
        </div>
        <button onClick={onClose} className="p-1.5 rounded-md text-slate-300 hover:bg-white/10">
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50">
        {messages.length === 0 && (
          <div className="space-y-4 py-4">
            <div className="rounded-xl bg-white border border-slate-200 p-4 text-sm text-slate-600">
              <div className="flex items-center gap-1.5 text-teal-700 font-medium mb-1">
                <Sparkles className="h-4 w-4" /> Welcome!
              </div>
              Ask me about programs, GPA eligibility, deadlines, required documents, scholarships, or your live application status. Sensitive topics are automatically escalated to a human counselor.
            </div>
            <div className="space-y-2">
              <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">Quick Questions</p>
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => sendMessage(s)}
                  className="w-full text-left text-xs bg-white border border-slate-200 hover:border-teal-500 rounded-lg px-3 py-2.5 text-slate-700 transition"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.sender_role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-[88%] rounded-xl px-3.5 py-2.5 text-sm shadow-sm ${
                m.sender_role === 'user'
                  ? 'bg-navy-800 text-white'
                  : 'bg-white border border-slate-200 text-slate-800'
              }`}
            >
              <div className="whitespace-pre-line leading-relaxed">{m.content}</div>
              {m.escalated && (
                <div className="mt-2 flex items-center gap-1.5 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-md px-2.5 py-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" /> Escalated to human counselor
                </div>
              )}
              {m.sources && m.sources.length > 0 && (
                <div className="mt-2.5 pt-2 border-t border-slate-100 space-y-1">
                  <p className="text-[10px] font-semibold uppercase text-slate-400 flex items-center gap-1">
                    <BookOpen className="h-3 w-3" /> Sources
                  </p>
                  {m.sources.map((src, idx) => (
                    <div key={idx} className="text-[11px] text-teal-700 bg-teal-50 rounded px-2 py-0.5 truncate">
                      {src.title}
                    </div>
                  ))}
                </div>
              )}
              {m.confidence_score != null && m.sender_role === 'assistant' && (
                <div className="mt-1.5 text-[10px] text-slate-400">
                  Confidence: {(m.confidence_score * 100).toFixed(0)}% • {m.provider || 'rag'}
                </div>
              )}
            </div>
          </div>
        ))}
        {sending && (
          <div className="text-xs text-slate-500 italic px-1">Retrieving institutional documents...</div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="p-3 border-t border-slate-200 bg-white flex items-center gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about admissions, aid, or deadlines..."
          className="input-field flex-1"
        />
        <button type="submit" disabled={sending || !input.trim()} className="btn-teal px-3 py-2">
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
};
