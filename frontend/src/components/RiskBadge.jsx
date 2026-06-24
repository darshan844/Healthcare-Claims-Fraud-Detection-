/**
 * Color-coded risk level badge pill.
 */
export default function RiskBadge({ level }) {
  const styles = {
    HIGH: 'bg-red-100 text-red-700 border-red-200',
    MEDIUM: 'bg-orange-100 text-orange-700 border-orange-200',
    LOW: 'bg-green-100 text-green-700 border-green-200',
  };

  const className = styles[level] || 'bg-slate-100 text-slate-700 border-slate-200';

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${className}`}
    >
      {level}
    </span>
  );
}
