import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import DashboardTab from './components/DashboardTab';
import DocumentsTab from './components/DocumentsTab';
import ReconciliationTab from './components/ReconciliationTab';
import EvaluationTab from './components/EvaluationTab';
import AuditTab from './components/AuditTab';
import SettingsTab from './components/SettingsTab';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  
  // Data states
  const [metrics, setMetrics] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [purchaseOrders, setPurchaseOrders] = useState([]);
  const [payments, setPayments] = useState([]);
  const [discrepancies, setDiscrepancies] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [settings, setSettings] = useState(null);
  const [evaluationResults, setEvaluationResults] = useState(null);

  // Loading states
  const [isRunningReconcile, setIsRunningReconcile] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isDeciding, setIsDeciding] = useState(false);
  const [isRunningBenchmark, setIsRunningBenchmark] = useState(false);
  const [isSavingSettings, setIsSavingSettings] = useState(false);

  // Global Toast Message
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'info') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  };

  // Initial Data Fetch
  const loadInitialData = async () => {
    try {
      const [mRes, invRes, poRes, payRes, discRes, logRes, setRes] = await Promise.all([
        fetch('/api/dashboard/metrics').then(r => r.json()).catch(() => null),
        fetch('/api/documents/invoices').then(r => r.json()).catch(() => []),
        fetch('/api/documents/purchase-orders').then(r => r.json()).catch(() => []),
        fetch('/api/documents/payments').then(r => r.json()).catch(() => []),
        fetch('/api/reconciliation/discrepancies').then(r => r.json()).catch(() => []),
        fetch('/api/audit/logs').then(r => r.json()).catch(() => []),
        fetch('/api/settings').then(r => r.json()).catch(() => null)
      ]);

      if (mRes) setMetrics(mRes);
      if (Array.isArray(invRes)) setInvoices(invRes);
      if (Array.isArray(poRes)) setPurchaseOrders(poRes);
      if (Array.isArray(payRes)) setPayments(payRes);
      if (Array.isArray(discRes)) setDiscrepancies(discRes);
      if (Array.isArray(logRes)) setAuditLogs(logRes);
      if (setRes) setSettings(setRes);
    } catch (err) {
      console.error('Failed to load initial data:', err);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  // Run Three-Way Reconciliation
  const handleRunReconcile = async () => {
    setIsRunningReconcile(true);
    try {
      const res = await fetch('/api/reconciliation/run', { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        showToast(`Reconciliation finished: ${data.invoices_evaluated} evaluated, ${data.discrepancies_found} discrepancies flagged.`, 'success');
        await loadInitialData();
      } else {
        showToast(`Reconciliation failed: ${data.detail || 'Error'}`, 'error');
      }
    } catch (err) {
      showToast(`Error running reconciliation: ${err.message}`, 'error');
    } finally {
      setIsRunningReconcile(false);
    }
  };

  // Seed Demo Data
  const handleSeedDemoData = async () => {
    try {
      const res = await fetch('/api/evaluation/seed-demo-data', { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        showToast('Demo dataset populated. Running 3-way matching...', 'success');
        await handleRunReconcile();
      }
    } catch (err) {
      showToast(`Error seeding demo data: ${err.message}`, 'error');
    }
  };

  // Upload Document
  const handleUploadDocument = async (file, docType) => {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('doc_type', docType);

      const res = await fetch('/api/documents/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (res.ok) {
        showToast(`Extracted ${data.created_records_count} records from ${file.name}`, 'success');
        await loadInitialData();
      } else {
        showToast(`Upload failed: ${data.detail || 'Error'}`, 'error');
      }
    } catch (err) {
      showToast(`Upload error: ${err.message}`, 'error');
    } finally {
      setIsUploading(false);
    }
  };

  // Correct Extracted Fields
  const handleCorrectExtraction = async (invoiceId, correctionData) => {
    try {
      const res = await fetch(`/api/documents/invoices/${invoiceId}/correct-extraction`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(correctionData)
      });
      const data = await res.json();
      if (res.ok) {
        showToast('Extraction verified & updated successfully.', 'success');
        await loadInitialData();
      }
    } catch (err) {
      showToast(`Correction error: ${err.message}`, 'error');
    }
  };

  // Fetch Side-by-Side Comparison
  const handleFetchSideBySide = async (discrepancyId) => {
    const res = await fetch(`/api/reconciliation/discrepancies/${discrepancyId}/side-by-side`);
    if (!res.ok) throw new Error('Failed to load side-by-side data');
    return await res.json();
  };

  // Make Reviewer Decision
  const handleMakeDecision = async (discrepancyId, action, reviewerName, notes) => {
    setIsDeciding(true);
    try {
      const res = await fetch(`/api/reconciliation/discrepancies/${discrepancyId}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action,
          reviewer_name: reviewerName,
          notes: notes || ''
        })
      });
      const data = await res.json();
      if (res.ok) {
        showToast(`Decision recorded: ${action} for ${data.case_id}`, 'success');
        await loadInitialData();
      }
    } catch (err) {
      showToast(`Decision error: ${err.message}`, 'error');
    } finally {
      setIsDeciding(false);
    }
  };

  // Run Benchmark Evaluation
  const handleRunBenchmark = async (sampleCount) => {
    setIsRunningBenchmark(true);
    try {
      const res = await fetch(`/api/evaluation/run-benchmark?n_samples=${sampleCount}`, {
        method: 'POST'
      });
      const data = await res.json();
      if (res.ok) {
        setEvaluationResults(data);
        showToast(`Benchmark completed: ${data.total_synthetic_samples} samples evaluated.`, 'success');
      }
    } catch (err) {
      showToast(`Benchmark error: ${err.message}`, 'error');
    } finally {
      setIsRunningBenchmark(false);
    }
  };

  // Update Settings
  const handleUpdateSettings = async (newSettings) => {
    setIsSavingSettings(true);
    try {
      const res = await fetch('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newSettings)
      });
      const data = await res.json();
      if (res.ok) {
        setSettings(data);
        showToast('Tolerance settings saved and logged.', 'success');
      }
    } catch (err) {
      showToast(`Settings error: ${err.message}`, 'error');
    } finally {
      setIsSavingSettings(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Toast Notification */}
      {toast && (
        <div style={{
          position: 'fixed',
          bottom: '24px',
          right: '24px',
          zIndex: 1000,
          background: toast.type === 'error' ? '#ef4444' : toast.type === 'success' ? '#10b981' : '#6366f1',
          color: 'white',
          padding: '0.75rem 1.25rem',
          borderRadius: '8px',
          fontSize: '0.85rem',
          fontWeight: 500,
          boxShadow: '0 10px 25px rgba(0,0,0,0.4)',
          transition: 'all 0.3s ease'
        }}>
          {toast.message}
        </div>
      )}

      {/* Header & Navbar */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onRunReconcile={handleRunReconcile}
        onSeedData={handleSeedDemoData}
        isRunning={isRunningReconcile}
      />

      {/* Main Content Pane */}
      <main style={{
        maxWidth: '1440px',
        width: '100%',
        margin: '0 auto',
        padding: '1.5rem',
        flex: 1
      }}>
        {activeTab === 'dashboard' && (
          <DashboardTab
            metrics={metrics}
            onNavigate={setActiveTab}
            onRunReconcile={handleRunReconcile}
          />
        )}

        {activeTab === 'documents' && (
          <DocumentsTab
            invoices={invoices}
            purchaseOrders={purchaseOrders}
            payments={payments}
            onUpload={handleUploadDocument}
            onCorrectExtraction={handleCorrectExtraction}
            isUploading={isUploading}
          />
        )}

        {activeTab === 'reconciliation' && (
          <ReconciliationTab
            discrepancies={discrepancies}
            onFetchSideBySide={handleFetchSideBySide}
            onMakeDecision={handleMakeDecision}
            isDeciding={isDeciding}
          />
        )}

        {activeTab === 'evaluation' && (
          <EvaluationTab
            evaluationResults={evaluationResults}
            onRunBenchmark={handleRunBenchmark}
            isRunningBenchmark={isRunningBenchmark}
          />
        )}

        {activeTab === 'audit' && (
          <AuditTab
            auditLogs={auditLogs}
          />
        )}

        {activeTab === 'settings' && (
          <SettingsTab
            settings={settings}
            onUpdateSettings={handleUpdateSettings}
            isSaving={isSavingSettings}
          />
        )}
      </main>

      {/* Footer */}
      <footer style={{
        borderTop: '1px solid #1f2937',
        padding: '1rem 1.5rem',
        fontSize: '0.75rem',
        color: '#6b7280',
        textAlign: 'center',
        background: '#0b0f19'
      }}>
        Reconcile: AI-Based Invoice Reconciliation System &bull; Fast, Explainable, Deterministic Three-Way Matching &bull; Exact Paise Arithmetic
      </footer>
    </div>
  );
}
