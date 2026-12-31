import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bell,
  Bot,
  Calendar,
  ChevronRight,
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  MessageSquare,
  Settings,
  UserCheck,
  Wallet,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { ChatbotDrawer } from './ChatbotDrawer';
import type { NotificationItem, RoleName } from '../types';

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  roles: RoleName[];
}

const NAV_ITEMS: NavItem[] = [
  // Student
  { label: 'Student Dashboard', to: '/student', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['STUDENT'] },
  { label: 'My Profile & GPA', to: '/student/profile', icon: <UserCheck className="h-4 w-4" />, roles: ['STUDENT'] },
  { label: 'Applications & Docs', to: '/student/applications', icon: <FileText className="h-4 w-4" />, roles: ['STUDENT'] },
  { label: 'Scholarships & Aid', to: '/student/scholarships', icon: <Wallet className="h-4 w-4" />, roles: ['STUDENT'] },
  { label: 'Events & Advising', to: '/student/events', icon: <Calendar className="h-4 w-4" />, roles: ['STUDENT'] },
  // Admin
  { label: 'Admin Analytics', to: '/admin', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['INSTITUTION_ADMIN', 'ADMISSION_OFFICER'] },
  { label: 'Reports & Forecasts', to: '/admin/analytics', icon: <FileText className="h-4 w-4" />, roles: ['INSTITUTION_ADMIN', 'ADMISSION_OFFICER', 'FINANCIAL_AID_OFFICER', 'RECRUITMENT_MANAGER'] },
  { label: 'Applications & Decisions', to: '/admin/applications', icon: <FileText className="h-4 w-4" />, roles: ['INSTITUTION_ADMIN', 'ADMISSION_OFFICER'] },
  { label: 'Programs, Users & RAG', to: '/admin/management', icon: <Settings className="h-4 w-4" />, roles: ['INSTITUTION_ADMIN', 'ADMISSION_OFFICER'] },
  // Reviewer
  { label: 'Reviewer Workspace', to: '/reviewer', icon: <ClipboardCheck className="h-4 w-4" />, roles: ['REVIEWER', 'INSTITUTION_ADMIN', 'ADMISSION_OFFICER'] },
  // Counselor
  { label: 'Counselor CRM', to: '/counselor', icon: <MessageSquare className="h-4 w-4" />, roles: ['COUNSELOR', 'INSTITUTION_ADMIN', 'ADMISSION_OFFICER'] },
  // Financial Aid
  { label: 'Financial Aid Portal', to: '/financial-aid', icon: <Wallet className="h-4 w-4" />, roles: ['FINANCIAL_AID_OFFICER', 'INSTITUTION_ADMIN'] },
  // Recruitment
  { label: 'Recruitment & Events', to: '/recruitment', icon: <Megaphone className="h-4 w-4" />, roles: ['RECRUITMENT_MANAGER', 'INSTITUTION_ADMIN'] },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, hasRole, logout } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => hasRole(...item.roles));

  const { data: unreadData } = useQuery({
    queryKey: ['unread-count'],
    queryFn: async () => (await api.get<{ unread_count: number }>('/notifications/unread-count')).data,
    refetchInterval: 30000,
    enabled: Boolean(user),
  });

  const { data: notifications } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get<NotificationItem[]>('/notifications')).data,
    enabled: notifOpen && Boolean(user),
  });

  const handleMarkAllRead = async () => {
    await api.post('/notifications/read-all');
    qc.invalidateQueries({ queryKey: ['unread-count'] });
    qc.invalidateQueries({ queryKey: ['notifications'] });
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const primaryRole = (user?.roles?.[0] || 'STUDENT').replace(/_/g, ' ');

  const SidebarContent = (
    <div className="flex flex-col h-full bg-navy-900 text-slate-200">
      <Link to="/" className="flex items-center gap-2.5 px-5 py-5 border-b border-white/10">
        <div className="h-9 w-9 rounded-lg bg-teal-600 flex items-center justify-center text-white shrink-0">
          <GraduationCap className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <div className="font-bold text-white text-sm leading-tight truncate">Nexgile–EduSage</div>
          <div className="text-[11px] text-teal-300 font-medium">Admission & Enrollment</div>
        </div>
      </Link>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {visibleNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to.split('/').length === 2}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                isActive
                  ? 'bg-teal-600 text-white shadow-sm'
                  : 'text-slate-300 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            {item.icon}
            <span className="truncate flex-1">{item.label}</span>
            <ChevronRight className="h-3.5 w-3.5 opacity-40" />
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-white/10 space-y-2">
        <button
          onClick={() => setChatOpen(true)}
          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium bg-white/10 hover:bg-teal-600/90 text-white transition"
        >
          <Bot className="h-4 w-4 text-teal-300" />
          <span>AI Admissions Assistant</span>
        </button>
        <div className="flex items-center justify-between px-3 py-2 rounded-lg bg-navy-800/80">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
            <p className="text-[10px] text-slate-400 truncate uppercase">{primaryRole}</p>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="p-1.5 rounded-md text-slate-400 hover:text-rose-300 hover:bg-white/5"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#f4f6f9]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 sticky top-0 h-screen">{SidebarContent}</aside>

      {/* Mobile Sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full shadow-2xl relative z-10">{SidebarContent}</div>
          <div className="flex-1 bg-slate-900/50" onClick={() => setSidebarOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            >
              {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-medium text-slate-500">
              <span className="h-2 w-2 rounded-full bg-teal-500" />
              Nexgile-EduSage University • Active Portal
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setChatOpen(true)}
              className="hidden sm:inline-flex items-center gap-1.5 text-xs font-medium text-teal-700 bg-teal-50 hover:bg-teal-100 border border-teal-200 px-3 py-1.5 rounded-full transition"
            >
              <Bot className="h-3.5 w-3.5" /> Ask AI Assistant
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                aria-label="Notifications"
              >
                <Bell className="h-5 w-5" />
                {(unreadData?.unread_count || 0) > 0 && (
                  <span className="absolute top-1 right-1 h-4 min-w-[16px] px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadData?.unread_count}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white rounded-xl border border-slate-200 shadow-xl z-40 overflow-hidden">
                  <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100">
                    <span className="text-sm font-semibold text-navy-900">Notifications</span>
                    <button onClick={handleMarkAllRead} className="text-xs text-teal-700 hover:underline">
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                    {(notifications || []).length === 0 ? (
                      <div className="p-5 text-center text-xs text-slate-400">No notifications yet.</div>
                    ) : (
                      (notifications || []).map((n) => (
                        <div key={n.id} className={`px-4 py-3 text-xs ${n.is_read ? 'bg-white' : 'bg-teal-50/40'}`}>
                          <p className="font-semibold text-slate-800">{n.title}</p>
                          <p className="text-slate-600 mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>

      <ChatbotDrawer open={chatOpen} onClose={() => setChatOpen(false)} />
    </div>
  );
};
