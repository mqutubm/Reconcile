import React, { useState } from 'react';
import { 
  Activity, 
  BarChart3, 
  Play, 
  CheckCircle2, 
  XCircle, 
  AlertCircle, 
  ScanLine, 
  Cpu, 
  ShieldCheck,
  Info
} from 'lucide-react';

export default function EvaluationTab({ 
  evaluationResults, 
  onRunBenchmark, 
  isRunningBenchmark 
}) {
  const [sampleCount, setSampleCount] = useState(300);

  const handleRun = async () => {
    await onRunBenchmark(sampleCount);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Top Banner & Benchmark Launcher */}
      <div className="card" style={{ background: '#111827' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={20} color="#818cf8" />
              Live Synthetic Benchmark & Tricky Cases Evaluation
            </h3>
            <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '0.25rem' }}>
              Generates several hundred PO, invoice, and payment sets with injected ground-truth errors. Evaluates Precision, Recall, F1, Rules vs Rules+ML, and tricky edge cases.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8rem' }}>
              <label style={{ color: '#9ca3af' }}>Synthetic Sets:</label>
              <select
                value={sampleCount}
                onChange={(e) => setSampleCount(parseInt(e.target.value, 10))}
                style={{ background: '#1f2937', color: '#fff', border: '1px solid #374151', padding: '0.35rem 0.6rem', borderRadius: '6px' }}
              >
                <option value={150}>150 sets</option>
                <option value={300}>300 sets (Default)</option>
                <option value={500}>500 sets (Extensive)</option>
              </select>
            </div>

            <button
              onClick={handleRun}
              disabled={isRunningBenchmark}
              className="btn btn-primary"
              style={{ fontSize: '0.85rem' }}
            >
              <Play size={14} />
              {isRunningBenchmark ? 'Running Benchmark...' : 'Run Live Benchmark'}
            </button>
          </div>
        </div>

        {/* Academic Transparency Note */}
        <div style={{
          marginTop: '1rem',
          padding: '0.6rem 0.85rem',
          background: 'rgba(59, 130, 246, 0.1)',
          border: '1px solid rgba(59, 130, 246, 0.25)',
          borderRadius: '6px',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
          fontSize: '0.75rem',
          color: '#93c5fd'
        }}>
          <Info size={16} />
          <span>
            <strong>Methodology Note:</strong> "Results on synthetic data are optimistic, and we say so clearly. In real-world finance environments, scan quality degradation and novel vendor billing formats introduce higher variance."
          </span>
        </div>
      </div>

      {!evaluationResults ? (
        <div className="card" style={{ padding: '3rem', textAlign: 'center', color: '#9ca3af' }}>
          Click 'Run Live Benchmark' to generate synthetic samples and compute live evaluation metrics.
        </div>
      ) : (
        <>
          {/* Key Metric Summary Cards */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: '1rem'
          }}>
            {/* Overall Accuracy */}
            <div className="card">
              <span style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Overall Accuracy</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#34d399', marginTop: '0.2rem' }}>
                {evaluationResults.overall_accuracy}%
              </div>
              <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.4rem' }}>
                Across {evaluationResults.total_synthetic_samples} evaluated triples
              </div>
            </div>

            {/* Rules Alone F1 */}
            <div className="card">
              <span style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Rules Alone (F1)</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#60a5fa', marginTop: '0.2rem' }}>
                {evaluationResults.rules_only_f1}%
              </div>
              <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.4rem' }}>
                Deterministic rules on known schemas
              </div>
            </div>

            {/* Rules + ML F1 */}
            <div className="card">
              <span style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Rules + ML (F1)</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#a78bfa', marginTop: '0.2rem' }}>
                {evaluationResults.rules_plus_ml_f1}%
              </div>
              <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.4rem' }}>
                Detects multivariate Isolation Forest anomalies
              </div>
            </div>

            {/* Injected Errors */}
            <div className="card">
              <span style={{ fontSize: '0.8rem', color: '#9ca3af' }}>Injected Ground Truth Errors</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f59e0b', marginTop: '0.2rem' }}>
                {evaluationResults.total_injected_errors}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.4rem' }}>
                Distributed across 9 error types
              </div>
            </div>
          </div>

          {/* Precision, Recall, F1 Table by Discrepancy Type */}
          <div className="card">
            <h4 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.85rem' }}>
              Detailed Performance Metrics by Discrepancy Type
            </h4>
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Discrepancy Category</th>
                    <th>Ground Truth Support</th>
                    <th>Precision (%)</th>
                    <th>Recall (%)</th>
                    <th>F1 Score (%)</th>
                    <th>Detection Mode</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(evaluationResults.by_type_metrics).map(([type, stats]) => (
                    <tr key={type}>
                      <td style={{ fontWeight: 600, color: '#f3f4f6' }}>
                        {type.replace(/_/g, ' ')}
                      </td>
                      <td>{stats.support} samples</td>
                      <td style={{ color: stats.precision >= 80 ? '#34d399' : '#f59e0b', fontWeight: 600 }}>
                        {stats.precision}%
                      </td>
                      <td style={{ color: stats.recall >= 80 ? '#34d399' : '#f59e0b', fontWeight: 600 }}>
                        {stats.recall}%
                      </td>
                      <td style={{ color: '#818cf8', fontWeight: 700 }}>
                        {stats.f1}%
                      </td>
                      <td>
                        <span style={{
                          fontSize: '0.7rem',
                          padding: '0.15rem 0.45rem',
                          borderRadius: '4px',
                          background: type === 'ANOMALY_UNUSUAL_AMOUNT' ? 'rgba(139, 92, 246, 0.2)' : 'rgba(59, 130, 246, 0.2)',
                          color: type === 'ANOMALY_UNUSUAL_AMOUNT' ? '#c4b5fd' : '#93c5fd'
                        }}>
                          {type === 'ANOMALY_UNUSUAL_AMOUNT' ? 'Isolation Forest (ML)' : 'Deterministic Rule Engine'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Hand-written Tricky Test Cases Results */}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem' }}>
              <div>
                <h4 style={{ fontSize: '0.95rem', fontWeight: 600 }}>
                  Hand-Written Tricky Test Cases
                </h4>
                <p style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
                  Specific boundary edge cases mandated by design specifications.
                </p>
              </div>
              <span className="badge badge-low">
                {evaluationResults.tricky_test_results.filter(t => t.status === 'PASSED').length} / {evaluationResults.tricky_test_results.length} Passed
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
              {evaluationResults.tricky_test_results.map((tc) => (
                <div key={tc.case_id} style={{
                  background: '#111827',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  padding: '0.75rem 1rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '0.5rem'
                }}>
                  <div style={{ maxWidth: '80%' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{ fontWeight: 700, fontSize: '0.8rem', color: '#818cf8' }}>{tc.case_id}</span>
                      <span style={{ fontWeight: 600, fontSize: '0.85rem', color: '#f3f4f6' }}>{tc.title}</span>
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.2rem' }}>
                      {tc.description}
                    </div>
                    <div style={{ fontSize: '0.7rem', color: '#6b7280', marginTop: '0.2rem' }}>
                      Expected Specification: {tc.expected_behavior}
                    </div>
                  </div>

                  <div>
                    {tc.status === 'PASSED' ? (
                      <span className="badge badge-low" style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                        <CheckCircle2 size={13} />
                        PASSED
                      </span>
                    ) : (
                      <span className="badge badge-critical" style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                        <XCircle size={13} />
                        FAILED
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* OCR Field Extraction Accuracy */}
          <div className="card">
            <h4 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <ScanLine size={18} color="#14b8a6" />
              OCR Field Extraction Accuracy (pdfplumber / Tesseract)
            </h4>
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: '1rem'
            }}>
              {Object.entries(evaluationResults.ocr_accuracy_metrics).map(([field, score]) => (
                <div key={field} style={{ background: '#111827', padding: '0.75rem', borderRadius: '6px', border: '1px solid #374151' }}>
                  <div style={{ fontSize: '0.75rem', color: '#9ca3af', textTransform: 'capitalize' }}>
                    {field.replace(/_/g, ' ')}
                  </div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#14b8a6', marginTop: '0.2rem' }}>
                    {score}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
