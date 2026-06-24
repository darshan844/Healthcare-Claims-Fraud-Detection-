import { useState } from 'react';
import RiskBadge from './RiskBadge';

function scoreColor(score) {
  if (score >= 70) return 'text-red-600';
  if (score >= 40) return 'text-orange-600';
  return 'text-green-600';
}

/**
 * Live provider fraud score lookup via POST /score-provider.
 */
export default function ScoreLookup() {
  const [providerId, setProviderId] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleLookup(e) {
    e.preventDefault();
    if (!providerId.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await fetch('/api/score-provider', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider_id: providerId.trim() }),
      });

      if (res.status === 404) {
        setError('Provider not found in system');
        return;
      }

      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || 'Lookup failed');
      }

      setResult(await res.json());
    } catch (err) {
      setError(err.message || 'Lookup failed');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-1 text-lg font-semibold text-slate-800">Live Score Lookup</h2>
      <p className="mb-4 text-sm text-slate-500">Check fraud score for any provider ID</p>

      <form onSubmit={handleLookup} className="flex flex-col gap-3 sm:flex-row">
        <input
          type="text"
          value={providerId}
          onChange={(e) => setProviderId(e.target.value)}
          placeholder="P-FRAUD-SUPERBILLER"
          className="flex-1 rounded-lg border border-slate-300 px-4 py-2.5 text-sm text-slate-800 placeholder:text-slate-400 focus:border-slate-500 focus:outline-none focus:ring-1 focus:ring-slate-500"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-slate-900 px-6 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
        >
          {loading ? 'Checking…' : 'Check Fraud Score'}
        </button>
      </form>

      {error && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {result && (
        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-sm text-slate-500">Provider ID</p>
              <p className="font-semibold text-slate-800">{result.provider_id}</p>
            </div>
            <RiskBadge level={result.risk_level} />
          </div>

          <div className="mt-4 flex items-end gap-2">
            <span className={`text-5xl font-bold ${scoreColor(result.fraud_score)}`}>
              {result.fraud_score.toFixed(1)}
            </span>
            <span className="mb-2 text-sm text-slate-500">/ 100 fraud score</span>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <p className="text-sm text-slate-500">Total Billed</p>
              <p className="font-semibold text-slate-800">
                ${result.total_billed?.toLocaleString(undefined, { maximumFractionDigits: 2 })}
              </p>
            </div>
            <div>
              <p className="text-sm text-slate-500">Claim Count</p>
              <p className="font-semibold text-slate-800">{result.claim_count}</p>
            </div>
          </div>

          <div className="mt-4">
            <p className="text-sm text-slate-500">Flagged Reason</p>
            <p className="text-sm text-slate-700">{result.flagged_reason}</p>
          </div>
        </div>
      )}
    </div>
  );
}
