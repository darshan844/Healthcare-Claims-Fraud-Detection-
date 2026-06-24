import { useEffect, useState } from 'react';

function formatCurrency(value) {
  if (value >= 1_000_000) {
    return `$${(value / 1_000_000).toFixed(2)}M`;
  }
  if (value >= 1_000) {
    return `$${(value / 1_000).toFixed(1)}K`;
  }
  return `$${value.toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
}

function formatNumber(value) {
  return value?.toLocaleString() ?? '—';
}

function SkeletonCard() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="skeleton mb-3 h-4 w-24" />
      <div className="skeleton h-8 w-32" />
    </div>
  );
}

/**
 * Four KPI metric cards fetched from dashboard summary.
 */
export default function SummaryCards() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchSummary() {
      try {
        const res = await fetch('/api/dashboard/summary');
        if (!res.ok) throw new Error('Failed to load summary');
        const data = await res.json();
        setSummary(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    fetchSummary();
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-700">
        Failed to load summary: {error}
      </div>
    );
  }

  const cards = [
    {
      label: 'Total Claims Processed',
      value: formatNumber(summary.total_claims),
      subtext: `${formatNumber(summary.total_providers)} providers analyzed`,
      className: 'bg-white',
    },
    {
      label: 'Providers Flagged HIGH',
      value: formatNumber(summary.high_risk_count),
      subtext: `${summary.fraud_detection_rate}% IF detection rate`,
      className: 'bg-red-50 border-red-200',
      valueClass: 'text-red-600',
    },
    {
      label: 'Total Billed At Risk',
      value: formatCurrency(summary.total_billed_at_risk),
      subtext: `${summary.medium_risk_count} medium-risk providers`,
      className: 'bg-white',
    },
    {
      label: 'Model Precision',
      value: `${summary.model_precision}%`,
      subtext: 'Based on labeled fraud data',
      className: 'bg-white',
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className={`rounded-xl border border-slate-200 p-6 shadow-sm ${card.className}`}
        >
          <p className="text-sm font-medium text-slate-500">{card.label}</p>
          <p className={`mt-2 text-3xl font-bold text-slate-800 ${card.valueClass || ''}`}>
            {card.value}
          </p>
          <p className="mt-1 text-sm text-slate-500">{card.subtext}</p>
        </div>
      ))}
    </div>
  );
}
