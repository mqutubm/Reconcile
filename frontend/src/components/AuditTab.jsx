import React, { useState } from 'react';
import { 
  History, 
  Download, 
  Search, 
  FileSpreadsheet, 
  ShieldCheck,
  User,
  Clock
} from 'lucide-react';

export default function AuditTab({ auditLogs }) {
  const [searchTerm, setSearchTerm] = useState('');

  const filteredLogs = auditLogs.filter(log => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      log.user_name.toLowerCase().includes(term) ||
      log.action_type.toLowerCase().includes(term) ||
      log.target_id.toLowerCase().includes(term) ||
      log.details.toLowerCase().includes(term)
    );
  });

  const handleExportCasesCsv = () => {
    window.open('/api/audit/export-csv', '_blank');
  };

  const handleExportAuditCsv = () => {
    window.open('/api/audit/export-audit-csv', '_blank');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Top Banner and Actions */}
      <div className="card" style={{ background: '#111827' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <History size={20} color="#818cf8" />
              Immutable Audit Trail & Regulatory Reporting
            </h3>
            <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '0.25rem' }}>
              Accountability by design: There are no silent corrections. Every upload, verification, match run, and reviewer decision is permanently recorded.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <button
              onClick={handleExportCasesCsv}
              className="btn btn-outline"
              style={{ fontSize: '0.8rem' }}
            >
              <Download size={14} />
              Export Cases CSV
            </button>
            <button
              onClick={handleExportAuditCsv}
              className="btn btn-primary"
              style={{ fontSize: '0.8rem' }}
            >
              <FileSpreadsheet size={14} />
              Export Audit Trail CSV
            </button>
          </div>
        </div>

        {/* Search bar */}
        <div style={{ marginTop: '1rem', position: 'relative', maxWidth: '400px' }}>
          <Search size={16} color="#9ca3af" style={{ position: 'absolute', left: '10px', top: '10px' }} />
          <input
            type="text"
            placeholder="Search by action, user, or target ID..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{
              width: '100%',
              padding: '0.45rem 0.75rem 0.45rem 2.2rem',
              background: '#1f2937',
              border: '1px solid #374151',
              borderRadius: '6px',
              color: '#fff',
              fontSize: '0.85rem'
            }}
          />
        </div>
      </div>

      {/* Audit Log Table */}
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Log ID</th>
              <th>Timestamp</th>
              <th>User</th>
              <th>Action Type</th>
              <th>Target</th>
              <th>Details & Justification</th>
            </tr>
          </thead>
          <tbody>
            {filteredLogs.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: '#9ca3af' }}>
                  No audit logs matching query.
                </td>
              </tr>
            ) : (
              filteredLogs.map((log) => (
                <tr key={log.id}>
                  <td style={{ color: '#818cf8', fontWeight: 600 }}>#{log.id}</td>
                  <td style={{ whiteSpace: 'nowrap', fontSize: '0.75rem', color: '#9ca3af' }}>
                    {log.timestamp}
                  </td>
                  <td>
                    <span style={{ fontWeight: 600, color: '#f3f4f6', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                      <User size={13} color="#9ca3af" />
                      {log.user_name}
                    </span>
                  </td>
                  <td>
                    <span style={{
                      fontSize: '0.75rem',
                      fontWeight: 600,
                      padding: '0.15rem 0.45rem',
                      borderRadius: '4px',
                      background: log.action_type.includes('APPROVE') ? 'rgba(16, 185, 129, 0.2)' :
                                  log.action_type.includes('REJECT') ? 'rgba(239, 68, 68, 0.2)' :
                                  log.action_type.includes('ESCALATE') ? 'rgba(245, 158, 11, 0.2)' : 'rgba(99, 102, 241, 0.2)',
                      color: log.action_type.includes('APPROVE') ? '#34d399' :
                             log.action_type.includes('REJECT') ? '#f87171' :
                             log.action_type.includes('ESCALATE') ? '#fbbf24' : '#a5b4fc'
                    }}>
                      {log.action_type}
                    </span>
                  </td>
                  <td style={{ fontSize: '0.8rem', color: '#d1d5db' }}>
                    {log.target_type}: {log.target_id}
                  </td>
                  <td style={{ fontSize: '0.8rem', color: '#e5e7eb', maxWidth: '400px' }}>
                    {log.details}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
