import { useEffect, useState } from 'react';
import FraudTable from './components/FraudTable';
import RiskDonutChart from './components/RiskDonutChart';
import ScoreLookup from './components/ScoreLookup';
import SummaryCards from './components/SummaryCards';
import TopFraudBarChart from './components/TopFraudBarChart';

function ShieldIcon() {
  return (
    <svg
      className="h-7 w-7 text-white"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285Z"
      />
    </svg>
  );
}

/**
 * Main dashboard layout with header, charts, lookup, and provider table.
 */
export default function App() {
  const [apiConnected, setApiConnected] = useState(false);

  useEffect(() => {
    async function checkHealth() {
      try {
        const res = await fetch('/api/health');
        setApiConnected(res.ok);
      } catch {
        setApiConnected(false);
      }
    }
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-slate-900 text-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <ShieldIcon />
            <h1 className="text-lg font-bold sm:text-xl">Healthcare Fraud Detection</h1>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                apiConnected ? 'bg-green-400' : 'bg-red-400'
              }`}
            />
            <span className="text-slate-300">
              {apiConnected ? 'API Connected' : 'API Disconnected'}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <SummaryCards />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <RiskDonutChart />
          </div>
          <div className="lg:col-span-8">
            <TopFraudBarChart />
          </div>
        </div>

        <ScoreLookup />
        <FraudTable />
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-sm text-slate-500">
        Powered by Isolation Forest + Graph Analysis | Data: Synthetic Medicare Claims
      </footer>
    </div>
  );
}
