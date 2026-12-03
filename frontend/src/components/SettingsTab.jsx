import React, { useState, useEffect } from 'react';
import { 
  Sliders, 
  Save, 
  ShieldCheck, 
  RotateCcw, 
  AlertCircle, 
  Check, 
  Cpu,
  Receipt
} from 'lucide-react';

export default function SettingsTab({ settings, onUpdateSettings, isSaving }) {
  const [tolerancePct, setTolerancePct] = useState(1.0);
  const [minRupees, setMinRupees] = useState(10.0);
  const [enableML, setEnableML] = useState(true);
  const [saveSuccess, setSaveSuccess] = useState(false);

  useEffect(() => {
    if (settings) {
      setTolerancePct(settings.tolerance_percentage ?? 1.0);
      setMinRupees(settings.min_tolerance_rupees ?? 10.0);
      setEnableML(settings.enable_ml_anomaly ?? true);
    }
  }, [settings]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    await onUpdateSettings({
      tolerance_percentage: parseFloat(tolerancePct),
      min_tolerance_rupees: parseFloat(minRupees),
      enable_ml_anomaly: enableML
    });
    setSaveSuccess(true);
    setTimeout(() => setSaveSuccess(false), 3000);
  };

  const handleResetDefaults = () => {
    setTolerancePct(1.0);
    setMinRupees(10.0);
    setEnableML(true);
  };

  return (
    <div style={{ maxWidth: '800px', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div className="card" style={{ background: '#111827' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Sliders size={20} color="#818cf8" />
          Tunable Sensitivity & Matching Tolerances
        </h3>
        <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '0.25rem' }}>
          Design Principle: Organizations can adjust tolerances to balance missed errors against false alarms. A configurable tolerance stops harmless rounding differences from flooding the review queue.
        </p>

        {saveSuccess && (
          <div style={{
            marginTop: '1rem',
            padding: '0.6rem 0.85rem',
            background: 'rgba(16, 185, 129, 0.15)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            borderRadius: '6px',
            color: '#34d399',
            fontSize: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem'
          }}>
            <Check size={16} />
            <span>Tolerance settings updated and permanently logged to audit trail.</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ marginTop: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {/* Percentage Tolerance */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
              <label style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f3f4f6' }}>
                Relative Tolerance Percentage (%):
              </label>
              <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#818cf8' }}>
                {tolerancePct}%
              </span>
            </div>
            <p style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.5rem' }}>
              Maximum allowable relative price or amount deviation (default: 1.0%).
            </p>
            <input
              type="number"
              step="0.1"
              min="0.0"
              max="10.0"
              value={tolerancePct}
              onChange={(e) => setTolerancePct(e.target.value)}
              style={{
                width: '100%',
                padding: '0.5rem',
                borderRadius: '6px',
                background: '#1f2937',
                border: '1px solid #374151',
                color: '#fff',
                fontSize: '0.9rem'
              }}
            />
          </div>

          {/* Absolute Minimum Tolerance (Rupees) */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
              <label style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f3f4f6' }}>
                Minimum Absolute Tolerance Floor (₹ INR):
              </label>
              <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#818cf8' }}>
                ₹{parseFloat(minRupees || 0).toFixed(2)} ({Math.round(parseFloat(minRupees || 0) * 100)} paise)
              </span>
            </div>
            <p style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.5rem' }}>
              Guards small transactions: Difference allowed is max(tolerance %, ₹10.00). Stored internally as integer paise.
            </p>
            <input
              type="number"
              step="0.5"
              min="0"
              value={minRupees}
              onChange={(e) => setMinRupees(e.target.value)}
              style={{
                width: '100%',
                padding: '0.5rem',
                borderRadius: '6px',
                background: '#1f2937',
                border: '1px solid #374151',
                color: '#fff',
                fontSize: '0.9rem'
              }}
            />
          </div>

          {/* ML Anomaly Toggle */}
          <div style={{
            background: '#1f2937',
            padding: '1rem',
            borderRadius: '8px',
            border: '1px solid #374151',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <Cpu size={22} color="#a78bfa" />
              <div>
                <div style={{ fontWeight: 600, fontSize: '0.85rem', color: '#f9fafb' }}>
                  Isolation Forest ML Anomaly Detection
                </div>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
                  Detects statistical patterns rules cannot express (e.g. abnormal vendor spikes or anomalous billing ratios).
                </div>
              </div>
            </div>

            <label style={{ position: 'relative', display: 'inline-block', width: '48px', height: '24px', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={enableML}
                onChange={(e) => setEnableML(e.target.checked)}
                style={{ opacity: 0, width: 0, height: 0 }}
              />
              <span style={{
                position: 'absolute',
                cursor: 'pointer',
                top: 0, left: 0, right: 0, bottom: 0,
                backgroundColor: enableML ? '#4f46e5' : '#374151',
                borderRadius: '24px',
                transition: '0.2s'
              }}>
                <span style={{
                  position: 'absolute',
                  height: '18px',
                  width: '18px',
                  left: enableML ? '26px' : '3px',
                  bottom: '3px',
                  backgroundColor: 'white',
                  borderRadius: '50%',
                  transition: '0.2s'
                }}></span>
              </span>
            </label>
          </div>

          {/* Statutory GST Bracket Notice */}
          <div style={{
            background: 'rgba(31, 41, 55, 0.4)',
            border: '1px solid #374151',
            borderRadius: '8px',
            padding: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.6rem'
          }}>
            <Receipt size={18} color="#14b8a6" />
            <div style={{ fontSize: '0.8rem', color: '#d1d5db' }}>
              <strong>Standard Statutory GST Rates:</strong> Invoices are deterministically validated against <strong>5%, 12%, 18%, and 28%</strong> GST slabs. Any non-standard tax rate is flagged as a high-severity tax error.
            </div>
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
            <button
              type="button"
              onClick={handleResetDefaults}
              className="btn btn-outline"
              style={{ fontSize: '0.85rem' }}
            >
              <RotateCcw size={14} />
              Reset Defaults
            </button>
            <button
              type="submit"
              disabled={isSaving}
              className="btn btn-primary"
              style={{ fontSize: '0.85rem' }}
            >
              <Save size={14} />
              {isSaving ? 'Saving...' : 'Save Sensitivity Settings'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
