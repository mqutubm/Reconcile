import React from 'react';
import { 
  AlertTriangle, 
  CheckCircle2, 
  Clock, 
  DollarSign, 
  ArrowRight, 
  TrendingUp,
  ShieldAlert,
  Percent,
  FileSpreadsheet
} from 'lucide-react';

export default function DashboardTab({ metrics, onNavigate, onRunReconcile }) {
  if (!metrics) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center', color: '#9ca3af' }}>
        Loading Accounts Payable Dashboard metrics...
      </div>
    );
  }

  const {
    total_invoices,
    fully_matched_count,
    open_discrepancies_count,
    resolved_cases_count,
    match_rate_percentage,
    money_at_risk_formatted,
    cases_by_type = {},
    cases_by_severity = {},
    recent_activity = []
  } = metrics;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Top Banner Alert if high money at risk */}
      {open_discrepancies_count > 0 && (
        <div style={{
          background: 'linear-gradient(90deg, rgba(239, 68, 68, 0.15) 0%, rgba(249, 115, 22, 0.1) 100%)',
          border: '1px solid rgba(239, 68, 68, 0.3)',
          borderRadius: '12px',
          padding: '1rem 1.5rem',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '1rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              background: 'rgba(239, 68, 68, 0.2)',
              padding: '0.5rem',
              borderRadius: '8px',
              color: '#f87171'
            }}>
              <ShieldAlert size={22} />
            </div>
            <div>
              <div style={{ fontWeight: 600, color: '#fef2f2', fontSize: '0.95rem' }}>
                Action Required: {open_discrepancies_count} Open Discrepancies Detected
              </div>
              <div style={{ fontSize: '0.8rem', color: '#fca5a5' }}>
                Total of <strong style={{ color: '#fff' }}>{money_at_risk_formatted}</strong> at risk across billing mismatches, tax deviations, and unauthorized surcharges.
              </div>
            </div>
          </div>
          <button
            onClick={() => onNavigate('reconciliation')}
            className="btn btn-primary"
            style={{ fontSize: '0.8rem', padding: '0.45rem 1rem' }}
          >
            Review Priority Cases
            <ArrowRight size={15} />
          </button>
        </div>
      )}

      {/* 4 Core AP Metrics Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
        gap: '1rem'
      }}>
        {/* Match Rate */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <span style={{ fontSize: '0.8rem', color: '#9ca3af', fontWeight: 500 }}>3-Way Match Rate</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f9fafb', marginTop: '0.25rem' }}>
                {match_rate_percentage}%
              </div>
            </div>
            <div style={{ background: 'rgba(16, 185, 129, 0.15)', color: '#34d399', padding: '0.5rem', borderRadius: '8px' }}>
              <CheckCircle2 size={20} />
            </div>
          </div>
          <div style={{ marginTop: '0.75rem' }}>
            <div style={{ height: '6px', width: '100%', background: '#374151', borderRadius: '3px', overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${match_rate_percentage}%`, background: '#10b981', borderRadius: '3px' }}></div>
            </div>
            <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.4rem' }}>
              {fully_matched_count} of {total_invoices} invoices agreed without dispute
            </div>
          </div>
        </div>

        {/* Money At Risk */}
        <div className="card" style={{ borderColor: open_discrepancies_count > 0 ? 'rgba(239, 68, 68, 0.4)' : '#374151' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <span style={{ fontSize: '0.8rem', color: '#9ca3af', fontWeight: 500 }}>Money at Risk (Disputed)</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f87171', marginTop: '0.25rem' }}>
                {money_at_risk_formatted}
              </div>
            </div>
            <div style={{ background: 'rgba(239, 68, 68, 0.15)', color: '#f87171', padding: '0.5rem', borderRadius: '8px' }}>
              <AlertTriangle size={20} />
            </div>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.8rem' }}>
            Computed in exact integer paise to protect cash flow
          </div>
        </div>

        {/* Open Discrepancies */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <span style={{ fontSize: '0.8rem', color: '#9ca3af', fontWeight: 500 }}>Cases In Review Queue</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f59e0b', marginTop: '0.25rem' }}>
                {open_discrepancies_count}
              </div>
            </div>
            <div style={{ background: 'rgba(245, 158, 11, 0.15)', color: '#fbbf24', padding: '0.5rem', borderRadius: '8px' }}>
              <Clock size={20} />
            </div>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.8rem' }}>
            {resolved_cases_count} cases resolved & logged to audit
          </div>
        </div>

        {/* Severity Critical & High */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <span style={{ fontSize: '0.8rem', color: '#9ca3af', fontWeight: 500 }}>High / Critical Cases</span>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f97316', marginTop: '0.25rem' }}>
                {(cases_by_severity.CRITICAL || 0) + (cases_by_severity.HIGH || 0)}
              </div>
            </div>
            <div style={{ background: 'rgba(249, 115, 22, 0.15)', color: '#fb923c', padding: '0.5rem', borderRadius: '8px' }}>
              <TrendingUp size={20} />
            </div>
          </div>
          <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '0.8rem', display: 'flex', gap: '0.5rem' }}>
            <span className="badge badge-critical">{cases_by_severity.CRITICAL || 0} Critical</span>
            <span className="badge badge-high">{cases_by_severity.HIGH || 0} High</span>
          </div>
        </div>
      </div>

      {/* Middle Grid: Discrepancy Categories Breakdown & Severity Breakdown */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
        gap: '1.5rem'
      }}>
        {/* Open Cases by Discrepancy Type */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Discrepancies by Rule Category</h3>
            <span style={{ fontSize: '0.75rem', color: '#9ca3af' }}>Deterministic Rules & ML</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {Object.keys(cases_by_type).length === 0 ? (
              <div style={{ padding: '1.5rem', textAlign: 'center', color: '#9ca3af', fontSize: '0.85rem' }}>
                No active discrepancies found. All invoices matched or queue clear.
              </div>
            ) : (
              Object.entries(cases_by_type).map(([type, count]) => {
                const total = open_discrepancies_count || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={type} style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                      <span style={{ fontWeight: 500, color: '#e5e7eb' }}>
                        {type.replace(/_/g, ' ')}
                      </span>
                      <span style={{ color: '#9ca3af', fontWeight: 600 }}>
                        {count} ({pct}%)
                      </span>
                    </div>
                    <div style={{ height: '6px', width: '100%', background: '#374151', borderRadius: '3px' }}>
                      <div style={{
                        height: '100%',
                        width: `${pct}%`,
                        background: type === 'DUPLICATE_INVOICE' || type === 'OVERPAYMENT' ? '#ef4444' : '#6366f1',
                        borderRadius: '3px'
                      }}></div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Recent AP Audit Activity */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Immutable Audit Activity</h3>
            <button
              onClick={() => onNavigate('audit')}
              className="btn btn-outline"
              style={{ fontSize: '0.75rem', padding: '0.25rem 0.6rem' }}
            >
              Full Log
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
            {recent_activity.length === 0 ? (
              <div style={{ padding: '1.5rem', textAlign: 'center', color: '#9ca3af', fontSize: '0.85rem' }}>
                No activity logged yet.
              </div>
            ) : (
              recent_activity.slice(0, 5).map((log) => (
                <div key={log.id} style={{
                  padding: '0.6rem 0.75rem',
                  background: 'rgba(31, 41, 55, 0.4)',
                  borderRadius: '6px',
                  border: '1px solid rgba(55, 65, 81, 0.5)',
                  fontSize: '0.8rem'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: '#9ca3af', marginBottom: '0.2rem' }}>
                    <span style={{ fontWeight: 600, color: '#a5b4fc' }}>{log.action_type}</span>
                    <span style={{ fontSize: '0.7rem' }}>{log.timestamp}</span>
                  </div>
                  <div style={{ color: '#d1d5db', wordBreak: 'break-word' }}>
                    {log.details}
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#6b7280', marginTop: '0.2rem' }}>
                    User: {log.user_name} &bull; Target: {log.target_id}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
