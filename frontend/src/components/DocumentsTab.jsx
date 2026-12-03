import React, { useState } from 'react';
import { 
  UploadCloud, 
  FileText, 
  AlertCircle, 
  CheckCircle2, 
  Edit3, 
  Check, 
  X, 
  FileSpreadsheet,
  FileBox,
  Eye,
  CreditCard
} from 'lucide-react';

export default function DocumentsTab({ 
  invoices, 
  purchaseOrders, 
  payments, 
  onUpload, 
  onCorrectExtraction, 
  isUploading 
}) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [docType, setDocType] = useState('INVOICE');
  const [viewSubTab, setViewSubTab] = useState('invoices'); // invoices, pos, payments
  const [editingInvoice, setEditingInvoice] = useState(null);

  // Form state for correction modal
  const [editVendor, setEditVendor] = useState('');
  const [editPoRef, setEditPoRef] = useState('');
  const [editDate, setEditDate] = useState('');
  const [editTotalPaise, setEditTotalPaise] = useState('');

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;
    await onUpload(selectedFile, docType);
    setSelectedFile(null);
  };

  const startEditInvoice = (inv) => {
    setEditingInvoice(inv);
    setEditVendor(inv.vendor_raw);
    setEditPoRef(inv.po_number_reference || '');
    setEditDate(inv.invoice_date);
    setEditTotalPaise(inv.total_amount_paise);
  };

  const handleSaveCorrection = async () => {
    if (!editingInvoice) return;
    await onCorrectExtraction(editingInvoice.id, {
      vendor_raw: editVendor,
      po_number_reference: editPoRef || null,
      invoice_date: editDate,
      total_amount_paise: parseInt(editTotalPaise, 10)
    });
    setEditingInvoice(null);
  };

  const pendingReviewInvoices = invoices.filter(i => i.needs_extraction_review);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Upload Box */}
      <div className="card" style={{ background: '#111827' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <UploadCloud size={20} color="#6366f1" />
          Ingest Accounts Payable Documents
        </h3>
        <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginBottom: '1.25rem' }}>
          Upload digital PDFs (pdfplumber), scanned images/receipts (OCR), or batch CSV files of Purchase Orders, Invoices, and Bank Payment records.
        </p>

        <form onSubmit={handleUploadSubmit} style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <label style={{ fontSize: '0.8rem', color: '#9ca3af', fontWeight: 500 }}>Document Type:</label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              style={{
                background: '#1f2937',
                color: '#f9fafb',
                border: '1px solid #374151',
                padding: '0.45rem 0.75rem',
                borderRadius: '6px',
                fontSize: '0.85rem'
              }}
            >
              <option value="INVOICE">Vendor Invoice</option>
              <option value="PO">Purchase Order (PO)</option>
              <option value="PAYMENT">Bank Payment Record</option>
            </select>
          </div>

          <input
            type="file"
            accept=".pdf,.csv,.png,.jpg,.jpeg"
            onChange={handleFileChange}
            style={{
              fontSize: '0.85rem',
              color: '#d1d5db',
              background: '#1f2937',
              border: '1px solid #374151',
              padding: '0.4rem',
              borderRadius: '6px'
            }}
          />

          <button
            type="submit"
            disabled={!selectedFile || isUploading}
            className="btn btn-primary"
            style={{ fontSize: '0.85rem' }}
          >
            {isUploading ? 'Extracting & Ingesting...' : 'Upload & Extract'}
          </button>
        </form>
      </div>

      {/* Pre-match Extraction Review Notice (Amber Box) */}
      {pendingReviewInvoices.length > 0 && (
        <div style={{
          background: 'rgba(245, 158, 11, 0.1)',
          border: '1px solid rgba(245, 158, 11, 0.3)',
          borderRadius: '10px',
          padding: '1rem 1.25rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.75rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#fbbf24', fontWeight: 600, fontSize: '0.9rem' }}>
            <AlertCircle size={18} />
            <span>Pre-Match Extraction Review: {pendingReviewInvoices.length} Documents Require Human Verification</span>
          </div>
          <p style={{ fontSize: '0.8rem', color: '#d1d5db' }}>
            As mandated by the design specifications, anything the OCR/extraction is unsure about is flagged for user correction before three-way matching starts.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {pendingReviewInvoices.map(inv => (
              <div key={inv.id} style={{
                background: '#1f2937',
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '0.75rem'
              }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.85rem', color: '#f3f4f6' }}>
                    {inv.invoice_number} &bull; {inv.vendor_raw}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
                    Extracted Amount: {inv.total_amount_formatted} &bull; Confidence Score: {(inv.confidence_score * 100).toFixed(0)}% &bull; Source: {inv.file_source}
                  </div>
                </div>
                <button
                  onClick={() => startEditInvoice(inv)}
                  className="btn btn-warning"
                  style={{ fontSize: '0.75rem', padding: '0.35rem 0.75rem' }}
                >
                  <Edit3 size={14} />
                  Review & Correct
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Editing Modal for Extraction Correction */}
      {editingInvoice && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100,
          padding: '1rem'
        }}>
          <div className="card" style={{ maxWidth: '500px', width: '100%', background: '#111827', border: '1px solid #4f46e5' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ fontSize: '1rem', fontWeight: 600, color: '#f9fafb' }}>
                Correct Extracted Fields ({editingInvoice.invoice_number})
              </h3>
              <button
                onClick={() => setEditingInvoice(null)}
                style={{ background: 'transparent', border: 'none', color: '#9ca3af', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem', fontSize: '0.85rem' }}>
              <div>
                <label style={{ display: 'block', color: '#9ca3af', marginBottom: '0.25rem' }}>Vendor Name (Raw):</label>
                <input
                  type="text"
                  value={editVendor}
                  onChange={(e) => setEditVendor(e.target.value)}
                  style={{ width: '100%', padding: '0.45rem', borderRadius: '6px', background: '#1f2937', border: '1px solid #374151', color: '#fff' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', color: '#9ca3af', marginBottom: '0.25rem' }}>PO Reference Number:</label>
                <input
                  type="text"
                  value={editPoRef}
                  onChange={(e) => setEditPoRef(e.target.value)}
                  placeholder="e.g. PO-2026-0891"
                  style={{ width: '100%', padding: '0.45rem', borderRadius: '6px', background: '#1f2937', border: '1px solid #374151', color: '#fff' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', color: '#9ca3af', marginBottom: '0.25rem' }}>Invoice Date (YYYY-MM-DD):</label>
                <input
                  type="text"
                  value={editDate}
                  onChange={(e) => setEditDate(e.target.value)}
                  style={{ width: '100%', padding: '0.45rem', borderRadius: '6px', background: '#1f2937', border: '1px solid #374151', color: '#fff' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', color: '#9ca3af', marginBottom: '0.25rem' }}>Total Amount in Whole Paise (1 Rupee = 100 paise):</label>
                <input
                  type="number"
                  value={editTotalPaise}
                  onChange={(e) => setEditTotalPaise(e.target.value)}
                  style={{ width: '100%', padding: '0.45rem', borderRadius: '6px', background: '#1f2937', border: '1px solid #374151', color: '#fff' }}
                />
                <span style={{ fontSize: '0.75rem', color: '#6366f1', marginTop: '0.2rem', display: 'block' }}>
                  Equivalent to: ₹{(parseInt(editTotalPaise || 0, 10) / 100).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1.25rem' }}>
              <button
                type="button"
                onClick={() => setEditingInvoice(null)}
                className="btn btn-outline"
                style={{ fontSize: '0.8rem' }}
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleSaveCorrection}
                className="btn btn-primary"
                style={{ fontSize: '0.8rem' }}
              >
                <Check size={14} />
                Confirm & Mark Verified
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Sub-Tabs for Invoices, POs, Payments */}
      <div style={{ display: 'flex', gap: '0.5rem', borderBottom: '1px solid #374151', paddingBottom: '0.5rem' }}>
        <button
          onClick={() => setViewSubTab('invoices')}
          className={`btn ${viewSubTab === 'invoices' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}
        >
          <FileText size={14} />
          Vendor Invoices ({invoices.length})
        </button>
        <button
          onClick={() => setViewSubTab('pos')}
          className={`btn ${viewSubTab === 'pos' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}
        >
          <FileBox size={14} />
          Purchase Orders ({purchaseOrders.length})
        </button>
        <button
          onClick={() => setViewSubTab('payments')}
          className={`btn ${viewSubTab === 'payments' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}
        >
          <CreditCard size={14} />
          Bank Payments ({payments.length})
        </button>
      </div>

      {/* Tables View */}
      {viewSubTab === 'invoices' && (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Invoice #</th>
                <th>PO Reference</th>
                <th>Normalized Vendor</th>
                <th>Date / Due</th>
                <th>Total (INR)</th>
                <th>Lines</th>
                <th>OCR Conf.</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {invoices.length === 0 ? (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '2rem', color: '#9ca3af' }}>
                    No invoices recorded. Upload a document or click 'Seed Demo Dataset'.
                  </td>
                </tr>
              ) : (
                invoices.map((inv) => (
                  <tr key={inv.id}>
                    <td style={{ fontWeight: 600, color: '#f3f4f6' }}>{inv.invoice_number}</td>
                    <td style={{ color: inv.po_number_reference ? '#a5b4fc' : '#9ca3af' }}>
                      {inv.po_number_reference || 'None'}
                    </td>
                    <td>
                      <div>{inv.vendor_normalized}</div>
                      <div style={{ fontSize: '0.7rem', color: '#6b7280' }}>Raw: {inv.vendor_raw}</div>
                    </td>
                    <td>
                      <div>{inv.invoice_date}</div>
                      <div style={{ fontSize: '0.7rem', color: '#9ca3af' }}>Due: {inv.due_date || 'N/A'}</div>
                    </td>
                    <td style={{ fontWeight: 600 }}>{inv.total_amount_formatted}</td>
                    <td>{inv.line_items ? inv.line_items.length : 0} items</td>
                    <td>
                      <span style={{
                        color: inv.confidence_score >= 0.9 ? '#34d399' : inv.confidence_score >= 0.75 ? '#fbbf24' : '#f87171',
                        fontWeight: 600
                      }}>
                        {(inv.confidence_score * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td>
                      <span className={`badge ${
                        inv.status === 'MATCHED' ? 'badge-low' :
                        inv.status === 'APPROVED' ? 'badge-low' :
                        inv.status === 'DISCREPANCY' ? 'badge-critical' : 'badge-medium'
                      }`}>
                        {inv.status}
                      </span>
                    </td>
                    <td>
                      <button
                        onClick={() => startEditInvoice(inv)}
                        className="btn btn-outline"
                        style={{ fontSize: '0.7rem', padding: '0.2rem 0.5rem' }}
                      >
                        <Edit3 size={12} />
                        Edit
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {viewSubTab === 'pos' && (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>PO Number</th>
                <th>Normalized Vendor</th>
                <th>PO Date</th>
                <th>Total Ordered (INR)</th>
                <th>Subtotal</th>
                <th>Tax Total</th>
                <th>Line Items</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {purchaseOrders.length === 0 ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '2rem', color: '#9ca3af' }}>
                    No purchase orders recorded.
                  </td>
                </tr>
              ) : (
                purchaseOrders.map((po) => (
                  <tr key={po.id}>
                    <td style={{ fontWeight: 600, color: '#f3f4f6' }}>{po.po_number}</td>
                    <td>{po.vendor_normalized}</td>
                    <td>{po.po_date}</td>
                    <td style={{ fontWeight: 600 }}>{po.total_amount_formatted}</td>
                    <td style={{ color: '#9ca3af' }}>₹{(po.subtotal_paise / 100).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                    <td style={{ color: '#9ca3af' }}>₹{(po.tax_total_paise / 100).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                    <td>{po.line_items ? po.line_items.length : 0} items</td>
                    <td>
                      <span className="badge badge-low">{po.status}</span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {viewSubTab === 'payments' && (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Payment Reference</th>
                <th>Invoice Reference</th>
                <th>Vendor</th>
                <th>Payment Date</th>
                <th>Amount Paid (INR)</th>
                <th>Method</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {payments.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2rem', color: '#9ca3af' }}>
                    No bank payments recorded.
                  </td>
                </tr>
              ) : (
                payments.map((py) => (
                  <tr key={py.id}>
                    <td style={{ fontWeight: 600, color: '#f3f4f6' }}>{py.payment_reference}</td>
                    <td style={{ color: '#a5b4fc' }}>{py.invoice_reference || 'Unlinked'}</td>
                    <td>{py.vendor_normalized}</td>
                    <td>{py.payment_date}</td>
                    <td style={{ fontWeight: 600, color: '#34d399' }}>{py.amount_paid_formatted}</td>
                    <td>{py.payment_method}</td>
                    <td>
                      <span className="badge badge-low">{py.status}</span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
