import { useCallback, useEffect, useMemo, useState } from 'react';
import RiskBadge from './RiskBadge';

const PAGE_SIZE = 15;
const SORT_COLUMNS = ['fraud_score', 'total_billed', 'claim_count'];

function FraudScoreBar({ score }) {
  let barColor = 'bg-green-500';
  if (score >= 70) barColor = 'bg-red-500';
  else if (score >= 40) barColor = 'bg-orange-500';

  return (
    <div className="flex min-w-[120px] items-center gap-2">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-200">
        <div
          className={`h-full rounded-full ${barColor}`}
          style={{ width: `${Math.min(score, 100)}%` }}
        />
      </div>
      <span className="w-8 text-right text-sm font-medium text-slate-700">
        {score.toFixed(1)}
      </span>
    </div>
  );
}

function SortIcon({ active, direction }) {
  if (!active) return <span className="text-slate-300">↕</span>;
  return <span className="text-slate-600">{direction === 'asc' ? '↑' : '↓'}</span>;
}

/**
 * Filterable, sortable, paginated provider fraud results table.
 */
export default function FraudTable() {
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [riskFilter, setRiskFilter] = useState('ALL');
  const [sortBy, setSortBy] = useState('fraud_score');
  const [sortDir, setSortDir] = useState('desc');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(0);

  const fetchProviders = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        risk_level: riskFilter,
        sort_by: sortBy,
        limit: '500',
      });
      const res = await fetch(`/api/dashboard/providers?${params}`);
      if (!res.ok) throw new Error('Failed to load providers');
      setProviders(await res.json());
    } catch {
      setProviders([]);
    } finally {
      setLoading(false);
    }
  }, [riskFilter, sortBy]);

  useEffect(() => {
    fetchProviders();
  }, [fetchProviders]);

  useEffect(() => {
    setPage(0);
  }, [riskFilter, search, sortBy, sortDir]);

  const filtered = useMemo(() => {
    let rows = [...providers];
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      rows = rows.filter((p) => p.provider_id.toLowerCase().includes(q));
    }
    rows.sort((a, b) => {
      const av = a[sortBy];
      const bv = b[sortBy];
      return sortDir === 'asc' ? av - bv : bv - av;
    });
    return rows;
  }, [providers, search, sortBy, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageRows = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  function handleSort(column) {
    if (!SORT_COLUMNS.includes(column)) return;
    if (sortBy === column) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(column);
      setSortDir('desc');
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-800">All Providers</h2>
          <p className="text-sm text-slate-500">{filtered.length} providers shown</p>
        </div>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            placeholder="Search provider ID…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none focus:ring-1 focus:ring-slate-500"
          />
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
          >
            <option value="ALL">ALL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[800px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              <th className="pb-3 pr-4 font-medium">Provider ID</th>
              <th className="pb-3 pr-4 font-medium">Risk Level</th>
              <th
                className="cursor-pointer pb-3 pr-4 font-medium hover:text-slate-800"
                onClick={() => handleSort('fraud_score')}
              >
                <span className="inline-flex items-center gap-1">
                  Fraud Score <SortIcon active={sortBy === 'fraud_score'} direction={sortDir} />
                </span>
              </th>
              <th
                className="cursor-pointer pb-3 pr-4 font-medium hover:text-slate-800"
                onClick={() => handleSort('total_billed')}
              >
                <span className="inline-flex items-center gap-1">
                  Total Billed <SortIcon active={sortBy === 'total_billed'} direction={sortDir} />
                </span>
              </th>
              <th
                className="cursor-pointer pb-3 pr-4 font-medium hover:text-slate-800"
                onClick={() => handleSort('claim_count')}
              >
                <span className="inline-flex items-center gap-1">
                  Claim Count <SortIcon active={sortBy === 'claim_count'} direction={sortDir} />
                </span>
              </th>
              <th className="pb-3 font-medium">Flagged Reason</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i} className="border-b border-slate-100">
                  <td colSpan={6} className="py-3">
                    <div className="skeleton h-6 w-full" />
                  </td>
                </tr>
              ))
            ) : pageRows.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-slate-500">
                  No providers found
                </td>
              </tr>
            ) : (
              pageRows.map((row) => (
                <tr key={row.provider_id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="py-3 pr-4 font-medium text-slate-800">{row.provider_id}</td>
                  <td className="py-3 pr-4">
                    <RiskBadge level={row.risk_level} />
                  </td>
                  <td className="py-3 pr-4">
                    <FraudScoreBar score={row.fraud_score} />
                  </td>
                  <td className="py-3 pr-4 text-slate-700">
                    ${row.total_billed.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                  </td>
                  <td className="py-3 pr-4 text-slate-700">{row.claim_count}</td>
                  <td className="max-w-xs py-3 text-slate-500">{row.flagged_reason}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <p className="text-sm text-slate-500">
          Page {page + 1} of {totalPages}
        </p>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            className="rounded-lg border border-slate-300 px-4 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Prev
          </button>
          <button
            type="button"
            onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={page >= totalPages - 1}
            className="rounded-lg border border-slate-300 px-4 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
