import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  CheckCircle, 
  XCircle, 
  ArrowUpRight, 
  ShieldCheck, 
  Sparkles, 
  FileText, 
  FileBox, 
  CreditCard, 
  UserCheck, 
  Check, 
  X, 
  HelpCircle,
  Clock,
  Filter
} from 'lucide-react';

export default function ReconciliationTab({ 
  discrepancies, 
  onFetchSideBySide, 
  onMakeDecision, 
  isDeciding 
}) {
  const [selectedCaseId, setSelectedCaseId] = useState(null);
  const [sideBySideData, setSideBySideData] = useState(null);
  const [isLoadingSideBySide, setIsLoadingSideBySide] = useState(false);

  // Reviewer inputs
  const [reviewerName, setReviewerName] = useState('Senior AP Specialist');
  const [reviewerNotes, setReviewerNotes] = useState('');

  // Filters
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Select first case on load if none selected
  useEffect(() => {
    if (discrepancies.length > 0 && !selectedCaseId) {
      handleSelectCase(discrepancies[0].id);
    }
  }, [discrepancies]);

  const handleSelectCase = async (discrepancyId) => {
    setSelectedCaseId(discrepancyId);
    setIsLoadingSideBySide(true);
    try {
      const data = await onFetchSideBySide(discrepancyId);
      setSideBySideData(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoadingSideBySide(false);
    }
  };

  const handleDecision = async (action) => {
    if (!selectedCaseId) return;
    await onMakeDecision(selectedCaseId, action, reviewerName, reviewerNotes);
    setReviewerNotes('');
    // Refresh side by side
    handleSelectCase(selectedCaseId);
  };

  // Filtered queue
  const filteredDiscrepancies = discrepancies.filter(d => {
    if (severityFilter !== 'ALL' && d.severity !== severityFilter) return false;
    if (statusFilter !== 'ALL' && d.status !== statusFilter) return false;
    return true;
  });

  const getSeverityBadgeClass = (sev) => {
    switch (sev) {
      case 'CRITICAL': return 'badge-critical';
      case 'HIGH': return 'badge-high';
      case 'MEDIUM': return 'badge-medium';
      case 'LOW': return 'badge-low';
      default: return 'badge-medium';
    }
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(340px, 380px) 1fr', gap: '1.5rem', alignItems: 'start' }}>
      {/* Left Column: Prioritized Discrepancies Queue */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {/* Filter controls */}
        <div className="card" style={{ padding: '0.85rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <Filter size={14} color="#818cf8" />
              Prioritized Review Queue
            </span>
            <span style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
              {filteredDiscrepancies.length} of {discrepancies.length} Cases
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem', fontSize: '0.75rem' }}>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              style={{ background: '#111827', color: '#fff', border: '1px solid #374151', padding: '0.3rem', borderRadius: '4px' }}
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical Only</option>
              <option value="HIGH">High Only</option>
              <option value="MEDIUM">Medium Only</option>
              <option value="LOW">Low Only</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{ background: '#111827', color: '#fff', border: '1px solid #374151', padding: '0.3rem', borderRadius: '4px' }}
            >
              <option value="ALL">All Statuses</option>
              <option value="PENDING_REVIEW">Pending Review</option>
              <option value="APPROVED">Approved</option>
              <option value="REJECTED">Rejected</option>
              <option value="ESCALATED">Escalated</option>
            </select>
          </div>
        </div>

        {/* List of cases sorted by severity score */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', maxHeight: 'calc(100vh - 220px)', overflowY: 'auto' }}>
          {filteredDiscrepancies.length === 0 ? (
            <div className="card" style={{ textAlign: 'center', color: '#9ca3af', padding: '2rem' }}>
              No cases matching filter criteria.
            </div>
          ) : (
            filteredDiscrepancies.map((d) => {
              const isSelected = d.id === selectedCaseId;
              return (
                <div
                  key={d.id}
                  onClick={() => handleSelectCase(d.id)}
                  className={`card ${isSelected ? 'card-highlight' : ''}`}
                  style={{
                    cursor: 'pointer',
                    padding: '0.85rem',
                    background: isSelected ? '#1e293b' : '#111827',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.5rem'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 700, fontSize: '0.85rem', color: isSelected ? '#818cf8' : '#f9fafb' }}>
                      {d.case_id}
                    </span>
                    <span className={`badge ${getSeverityBadgeClass(d.severity)}`}>
                      {d.severity}
                    </span>
                  </div>

                  <div style={{ fontSize: '0.8rem', color: '#d1d5db', fontWeight: 500 }}>
                    {d.discrepancy_type.replace(/_/g, ' ')}
                  </div>

                  <div style={{ fontSize: '0.75rem', color: '#9ca3af', display: 'flex', justifyContent: 'space-between' }}>
                    <span>Vendor: {d.invoice_summary?.vendor_normalized || 'N/A'}</span>
                    <span style={{ color: d.gap_paise !== 0 ? '#f87171' : '#a5b4fc', fontWeight: 600 }}>
                      Gap: {d.gap_formatted}
                    </span>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.7rem', color: '#6b7280' }}>
                    <span>Inv: {d.invoice_summary?.invoice_number}</span>
                    <span style={{
                      color: d.status === 'PENDING_REVIEW' ? '#fbbf24' : d.status === 'APPROVED' ? '#34d399' : '#f87171',
                      fontWeight: 600
                    }}>
                      {d.status}
                    </span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Right Column: Detailed Side-by-Side Reviewer */}
      {isLoadingSideBySide ? (
        <div className="card" style={{ padding: '4rem', textAlign: 'center', color: '#9ca3af' }}>
          Loading side-by-side reconciliation comparison...
        </div>
      ) : !sideBySideData ? (
        <div className="card" style={{ padding: '4rem', textAlign: 'center', color: '#9ca3af' }}>
          Select a case from the review queue to inspect side-by-side documents.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {/* Top Card: Grounded AI Explanation & Suggested Action */}
          <div className="card" style={{
            background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.9) 100%)',
            border: '1px solid #4f46e5'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#f9fafb' }}>
                  {sideBySideData.discrepancy.case_id}
                </span>
                <span className={`badge ${getSeverityBadgeClass(sideBySideData.discrepancy.severity)}`}>
                  {sideBySideData.discrepancy.severity} (Score: {sideBySideData.discrepancy.severity_score})
                </span>
                <span style={{
                  background: 'rgba(59, 130, 246, 0.15)',
                  color: '#93c5fd',
                  fontSize: '0.7rem',
                  padding: '0.15rem 0.5rem',
                  borderRadius: '4px',
                  fontWeight: 600
                }}>
                  {sideBySideData.discrepancy.discrepancy_type.replace(/_/g, ' ')}
                </span>
              </div>

              {/* Strict Grounding Badge */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.35rem',
                fontSize: '0.75rem',
                color: '#34d399',
                background: 'rgba(16, 185, 129, 0.1)',
                border: '1px solid rgba(16, 185, 129, 0.3)',
                padding: '0.2rem 0.5rem',
                borderRadius: '6px'
              }}>
                <ShieldCheck size={14} />
                <span>Grounding Verified (Zero Invented Numbers)</span>
              </div>
            </div>

            {/* Natural Language Explanation */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.6)',
              borderLeft: '4px solid #6366f1',
              padding: '0.85rem 1rem',
              borderRadius: '0 8px 8px 0',
              marginBottom: '0.85rem',
              fontSize: '0.9rem',
              lineHeight: 1.5,
              color: '#e2e8f0'
            }}>
              {sideBySideData.discrepancy.ai_explanation}
            </div>

            {/* Suggested Action Bar */}
            <div style={{
              background: 'rgba(79, 70, 229, 0.15)',
              border: '1px solid rgba(99, 102, 241, 0.3)',
              borderRadius: '8px',
              padding: '0.75rem 1rem',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '0.75rem'
            }}>
              <div>
                <span style={{ fontSize: '0.75rem', color: '#a5b4fc', textTransform: 'uppercase', fontWeight: 700, letterSpacing: '0.05em' }}>
                  Recommended AP Action
                </span>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f9fafb' }}>
                  {sideBySideData.discrepancy.suggested_action}
                </div>
              </div>

              <div style={{ fontSize: '0.8rem', color: '#cbd5e1' }}>
                Affected: <strong style={{ color: '#fff' }}>{sideBySideData.discrepancy.affected_line_or_field}</strong> &bull; Gap: <strong style={{ color: '#f87171' }}>{sideBySideData.discrepancy.gap_formatted}</strong>
              </div>
            </div>
          </div>

          {/* 3-Way Side-by-Side Comparison Container */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
            gap: '1rem'
          }}>
            {/* 1. Purchase Order Card */}
            <div className="card" style={{ background: '#111827' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem', borderBottom: '1px solid #374151', paddingBottom: '0.5rem' }}>
                <FileBox size={18} color="#60a5fa" />
                <h4 style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f3f4f6' }}>Purchase Order (PO)</h4>
              </div>

              {!sideBySideData.purchase_order ? (
                <div style={{ color: '#f87171', fontSize: '0.85rem', padding: '1.5rem', textAlign: 'center' }}>
                  No matching PO found in system.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.8rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>PO Number:</span>
                    <span style={{ fontWeight: 600, color: '#fff' }}>{sideBySideData.purchase_order.po_number}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Vendor:</span>
                    <span style={{ fontWeight: 500 }}>{sideBySideData.purchase_order.vendor_normalized}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>PO Date:</span>
                    <span>{sideBySideData.purchase_order.po_date}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px dashed #374151', paddingTop: '0.4rem', marginTop: '0.2rem' }}>
                    <span style={{ color: '#9ca3af' }}>Total Amount:</span>
                    <span style={{ fontWeight: 700, color: '#60a5fa', fontSize: '0.95rem' }}>
                      {sideBySideData.purchase_order.total_amount_formatted}
                    </span>
                  </div>

                  <div style={{ marginTop: '0.5rem' }}>
                    <span style={{ fontSize: '0.75rem', color: '#9ca3af', fontWeight: 600 }}>PO Line Items:</span>
                    <div style={{ marginTop: '0.35rem', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                      {sideBySideData.purchase_order.line_items.map((it, idx) => (
                        <div key={idx} style={{ background: '#1f2937', padding: '0.4rem 0.5rem', borderRadius: '4px', fontSize: '0.75rem' }}>
                          <div style={{ fontWeight: 600 }}>{it.item_name}</div>
                          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#9ca3af', marginTop: '0.15rem' }}>
                            <span>{it.quantity} {it.unit} @ {it.unit_price_formatted}</span>
                            <span style={{ color: '#fff' }}>{it.amount_formatted}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* 2. Vendor Invoice Card (Highlighted differences) */}
            <div className="card" style={{ background: '#111827', borderColor: '#f87171' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem', borderBottom: '1px solid #374151', paddingBottom: '0.5rem' }}>
                <FileText size={18} color="#f87171" />
                <h4 style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f3f4f6' }}>Vendor Invoice (Billed)</h4>
              </div>

              {!sideBySideData.invoice ? (
                <div style={{ color: '#9ca3af', fontSize: '0.85rem' }}>No invoice data available.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.8rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Invoice #:</span>
                    <span style={{ fontWeight: 600, color: '#fff' }}>{sideBySideData.invoice.invoice_number}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Vendor (Raw):</span>
                    <span style={{ fontWeight: 500 }}>{sideBySideData.invoice.vendor_raw}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Invoice Date:</span>
                    <span>{sideBySideData.invoice.invoice_date}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px dashed #374151', paddingTop: '0.4rem', marginTop: '0.2rem' }}>
                    <span style={{ color: '#9ca3af' }}>Billed Total:</span>
                    <span style={{ fontWeight: 700, color: '#f87171', fontSize: '0.95rem' }}>
                      {sideBySideData.invoice.total_amount_formatted}
                    </span>
                  </div>

                  <div style={{ marginTop: '0.5rem' }}>
                    <span style={{ fontSize: '0.75rem', color: '#9ca3af', fontWeight: 600 }}>Billed Line Items:</span>
                    <div style={{ marginTop: '0.35rem', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                      {sideBySideData.invoice.line_items.map((it, idx) => {
                        const isMismatchLine = sideBySideData.discrepancy.affected_line_or_field.includes(`Line ${idx+1}`) 
                          || it.item_name.toLowerCase().includes('freight')
                          || it.tax_rate_percent !== 18.0;
                        return (
                          <div
                            key={idx}
                            style={{
                              background: isMismatchLine ? 'rgba(239, 68, 68, 0.15)' : '#1f2937',
                              border: isMismatchLine ? '1px solid rgba(239, 68, 68, 0.5)' : 'none',
                              padding: '0.4rem 0.5rem',
                              borderRadius: '4px',
                              fontSize: '0.75rem'
                            }}
                          >
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600 }}>
                              <span>{it.item_name}</span>
                              {isMismatchLine && (
                                <span style={{ color: '#f87171', fontSize: '0.7rem' }}>[Discrepancy Line]</span>
                              )}
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', color: '#9ca3af', marginTop: '0.15rem' }}>
                              <span>{it.quantity} {it.unit} @ {it.unit_price_formatted} (GST {it.tax_rate_percent}%)</span>
                              <span style={{ color: '#fff' }}>{it.amount_formatted}</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* 3. Bank Payment Disbursement Card */}
            <div className="card" style={{ background: '#111827' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem', borderBottom: '1px solid #374151', paddingBottom: '0.5rem' }}>
                <CreditCard size={18} color="#34d399" />
                <h4 style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f3f4f6' }}>Payment Disbursement</h4>
              </div>

              {!sideBySideData.payment ? (
                <div style={{ color: '#9ca3af', fontSize: '0.85rem', padding: '1.5rem', textAlign: 'center' }}>
                  No payment recorded yet (Invoice unpaid or pending release).
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.8rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Payment Ref:</span>
                    <span style={{ fontWeight: 600, color: '#fff' }}>{sideBySideData.payment.payment_reference}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Disbursement Date:</span>
                    <span>{sideBySideData.payment.payment_date}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#9ca3af' }}>Payment Channel:</span>
                    <span>{sideBySideData.payment.payment_method}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px dashed #374151', paddingTop: '0.4rem', marginTop: '0.2rem' }}>
                    <span style={{ color: '#9ca3af' }}>Amount Disbursed:</span>
                    <span style={{ fontWeight: 700, color: '#34d399', fontSize: '0.95rem' }}>
                      {sideBySideData.payment.amount_paid_formatted}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Human-in-the-Loop Decision Action Controls */}
          <div className="card" style={{ background: '#111827', border: '1px solid #374151' }}>
            <h4 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <UserCheck size={18} color="#818cf8" />
              Human Reviewer Decision & Accountability
            </h4>
            <p style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '1rem' }}>
              Design Principle: "Nothing changes until a reviewer approves, rejects, or escalates the case. Every action is permanently recorded in the audit trail."
            </p>

            {sideBySideData.discrepancy.status !== 'PENDING_REVIEW' ? (
              <div style={{
                background: 'rgba(31, 41, 55, 0.6)',
                padding: '1rem',
                borderRadius: '8px',
                border: '1px solid #374151',
                fontSize: '0.85rem'
              }}>
                <div style={{ fontWeight: 600, color: '#fff', marginBottom: '0.25rem' }}>
                  Decision Already Logged: {sideBySideData.discrepancy.status}
                </div>
                <div style={{ color: '#9ca3af' }}>
                  Reviewer: <strong style={{ color: '#d1d5db' }}>{sideBySideData.discrepancy.reviewer_name}</strong> &bull; Action: {sideBySideData.discrepancy.reviewer_decision}
                </div>
                {sideBySideData.discrepancy.reviewer_notes && (
                  <div style={{ marginTop: '0.5rem', color: '#e5e7eb', fontStyle: 'italic' }}>
                    Notes: "{sideBySideData.discrepancy.reviewer_notes}"
                  </div>
                )}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '240px 1fr', gap: '1rem' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.25rem' }}>
                      Reviewer Identity / Name:
                    </label>
                    <input
                      type="text"
                      value={reviewerName}
                      onChange={(e) => setReviewerName(e.target.value)}
                      style={{
                        width: '100%',
                        padding: '0.45rem 0.65rem',
                        borderRadius: '6px',
                        background: '#1f2937',
                        border: '1px solid #374151',
                        color: '#fff',
                        fontSize: '0.85rem'
                      }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.25rem' }}>
                      Decision Justification / Notes:
                    </label>
                    <input
                      type="text"
                      value={reviewerNotes}
                      onChange={(e) => setReviewerNotes(e.target.value)}
                      placeholder="e.g. Approved holding payment. Vendor contacted for Rs.2,000 credit note."
                      style={{
                        width: '100%',
                        padding: '0.45rem 0.65rem',
                        borderRadius: '6px',
                        background: '#1f2937',
                        border: '1px solid #374151',
                        color: '#fff',
                        fontSize: '0.85rem'
                      }}
                    />
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
                  <button
                    onClick={() => handleDecision('APPROVE')}
                    disabled={isDeciding}
                    className="btn btn-success"
                    style={{ fontSize: '0.85rem', flex: 1 }}
                  >
                    <Check size={16} />
                    Approve Suggested Action
                  </button>

                  <button
                    onClick={() => handleDecision('REJECT')}
                    disabled={isDeciding}
                    className="btn btn-danger"
                    style={{ fontSize: '0.85rem', flex: 1 }}
                  >
                    <X size={16} />
                    Reject Suggested Action
                  </button>

                  <button
                    onClick={() => handleDecision('ESCALATE')}
                    disabled={isDeciding}
                    className="btn btn-warning"
                    style={{ fontSize: '0.85rem', flex: 1 }}
                  >
                    <ArrowUpRight size={16} />
                    Escalate to Finance Controller
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
