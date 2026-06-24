import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const RISK_COLORS = {
  HIGH: '#ef4444',
  MEDIUM: '#f97316',
  LOW: '#22c55e',
};

function shortenId(id) {
  return id.length > 12 ? `${id.slice(0, 12)}…` : id;
}

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const data = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm shadow-lg">
      <p className="font-semibold text-slate-800">{data.provider_id}</p>
      <p className="text-slate-600">Score: {data.fraud_score.toFixed(1)}</p>
      <p className="text-slate-600">Risk: {data.risk_level}</p>
      <p className="text-slate-600">
        Billed: ${data.total_billed.toLocaleString(undefined, { maximumFractionDigits: 0 })}
      </p>
      <p className="mt-1 max-w-xs text-slate-500">{data.flagged_reason}</p>
    </div>
  );
}

/**
 * Horizontal bar chart of top 10 highest fraud-score providers.
 */
export default function TopFraudBarChart() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchTopFraud() {
      try {
        const res = await fetch('/api/dashboard/top-fraud?limit=10');
        if (!res.ok) throw new Error('Failed to load top fraud');
        const providers = await res.json();
        setData(
          providers.map((p) => ({
            ...p,
            shortId: shortenId(p.provider_id),
          }))
        );
      } catch {
        setData([]);
      } finally {
        setLoading(false);
      }
    }
    fetchTopFraud();
  }, []);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-1 text-lg font-semibold text-slate-800">Top 10 Fraud Providers</h2>
      <p className="mb-4 text-sm text-slate-500">Highest fraud scores (0–100)</p>

      {loading ? (
        <div className="skeleton h-80 w-full" />
      ) : (
        <ResponsiveContainer width="100%" height={360}>
          <BarChart data={data} layout="vertical" margin={{ left: 10, right: 30 }}>
            <CartesianGrid strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12 }} />
            <YAxis
              type="category"
              dataKey="shortId"
              width={100}
              tick={{ fontSize: 11 }}
            />
            <Tooltip content={<CustomTooltip />} />
            <ReferenceLine
              x={70}
              stroke="#ef4444"
              strokeDasharray="4 4"
              label={{ value: 'HIGH', position: 'top', fontSize: 11, fill: '#ef4444' }}
            />
            <ReferenceLine
              x={40}
              stroke="#f97316"
              strokeDasharray="4 4"
              label={{ value: 'MEDIUM', position: 'top', fontSize: 11, fill: '#f97316' }}
            />
            <Bar dataKey="fraud_score" radius={[0, 4, 4, 0]}>
              {data.map((entry) => (
                <Cell key={entry.provider_id} fill={RISK_COLORS[entry.risk_level]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
