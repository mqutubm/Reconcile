import React from 'react';
import { 
  FileCheck2, 
  LayoutDashboard, 
  Files, 
  GitCompare, 
  Activity, 
  History, 
  Sliders, 
  RotateCw,
  Sparkles,
  ShieldCheck
} from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, onRunReconcile, onSeedData, isRunning }) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'documents', label: 'Documents & Ingestion', icon: Files },
    { id: 'reconciliation', label: 'Reconciliation Queue', icon: GitCompare },
    { id: 'evaluation', label: 'Evaluation & Benchmarks', icon: Activity },
    { id: 'audit', label: 'Audit Trail', icon: History },
    { id: 'settings', label: 'Tolerance Settings', icon: Sliders },
  ];

  return (
    <header style={{
      backgroundColor: '#111827',
      borderBottom: '1px solid #374151',
      position: 'sticky',
      top: 0,
      zIndex: 50
    }}>
      {/* Top Banner Bar */}
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        padding: '0.75rem 1.5rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '1rem'
      }}>
        {/* Brand */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{
            background: 'linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%)',
            width: '40px',
            height: '40px',
            borderRadius: '10px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            boxShadow: '0 4px 14px rgba(79, 70, 229, 0.4)'
          }}>
            <FileCheck2 size={24} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <span style={{ fontSize: '1.25rem', fontWeight: '700', letterSpacing: '-0.025em', color: '#f9fafb' }}>
                Reconcile
              </span>
              <span style={{
                background: 'rgba(99, 102, 241, 0.2)',
                color: '#a5b4fc',
                fontSize: '0.7rem',
                fontWeight: 600,
                padding: '0.1rem 0.45rem',
                borderRadius: '4px',
                border: '1px solid rgba(99, 102, 241, 0.3)'
              }}>
                AP 3-WAY MATCH
              </span>
            </div>
            <p style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
              Deterministic Rule Engine &bull; Isolation Forest &bull; Grounded Explanations
            </p>
          </div>
        </div>

        {/* System Badges & Quick Action Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.35rem',
            padding: '0.25rem 0.6rem',
            borderRadius: '6px',
            background: '#1f2937',
            border: '1px solid #374151',
            fontSize: '0.75rem',
            color: '#34d399'
          }}>
            <ShieldCheck size={14} />
            <span>Whole Paise Exact Math</span>
          </div>

          <button
            onClick={onSeedData}
            className="btn btn-outline"
            style={{ fontSize: '0.75rem', padding: '0.4rem 0.75rem' }}
            title="Load demo POs, Invoices, and known discrepancy cases"
          >
            <Sparkles size={14} color="#818cf8" />
            Seed Demo Dataset
          </button>

          <button
            onClick={onRunReconcile}
            disabled={isRunning}
            className="btn btn-primary"
            style={{ fontSize: '0.75rem', padding: '0.4rem 0.9rem' }}
          >
            <RotateCw size={14} className={isRunning ? 'animate-spin' : ''} />
            {isRunning ? 'Reconciling...' : 'Run 3-Way Match'}
          </button>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        padding: '0 1.5rem',
        display: 'flex',
        gap: '0.5rem',
        overflowX: 'auto'
      }}>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                padding: '0.75rem 1rem',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #6366f1' : '2px solid transparent',
                color: isActive ? '#f9fafb' : '#9ca3af',
                fontWeight: isActive ? '600' : '500',
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
                whiteSpace: 'nowrap'
              }}
            >
              <Icon size={16} color={isActive ? '#818cf8' : '#9ca3af'} />
              {item.label}
            </button>
          );
        })}
      </div>
    </header>
  );
}
