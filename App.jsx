import { useCallback, useEffect, useState } from "react";

const API = "/api";
const money = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" });

async function request(path, options) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

function App() {
  const [customers, setCustomers] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [meters, setMeters] = useState([]);
  const [readings, setReadings] = useState([]);
  const [bills, setBills] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    setError("");
    try {
      const [customerData, accountData, meterData, readingData, billData] = await Promise.all([
        request("/customers"),
        request("/accounts"),
        request("/meters"),
        request("/readings"),
        request("/bills"),
      ]);
      setCustomers(customerData);
      setAccounts(accountData);
      setMeters(meterData);
      setReadings(readingData);
      setBills(billData);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function generateBill(accountId) {
    setBusy(true);
    setError("");
    try {
      await request("/bills/generate", {
        method: "POST",
        body: JSON.stringify({ account_id: Number(accountId) }),
      });
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const customerName = (accountId) => {
    const account = accounts.find((item) => item.id === accountId);
    return customers.find((item) => item.id === account?.customer_id)?.full_name || `Account ${accountId}`;
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-mark">W</div>
        <div className="brand-name">DIS <span>Water</span></div>
        <div className="nav-label">WORKSPACE</div>
        <a className="nav-item active" href="#overview"><span>▦</span> Overview</a>
        <a className="nav-item" href="#meters"><span>◉</span> Meters</a>
        <a className="nav-item" href="#billing"><span>▤</span> Billing</a>
        <div className="sidebar-bottom">
          <div className="online-dot" /> System operational
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div><p className="eyebrow">WATER MANAGEMENT</p><h1>Overview</h1></div>
          <button className="refresh-button" onClick={refresh} aria-label="Refresh dashboard">↻ <span>Refresh</span></button>
        </header>

        {error && <div className="alert" role="alert">{error}</div>}

        <section className="stats-grid" aria-label="Summary">
          <article className="stat-card"><div className="stat-icon blue">♙</div><div><p>Customers</p><strong>{customers.length}</strong></div><small>Registered accounts</small></article>
          <article className="stat-card"><div className="stat-icon aqua">◉</div><div><p>Active meters</p><strong>{meters.filter((meter) => meter.status === "active").length}</strong></div><small>Connected devices</small></article>
          <article className="stat-card"><div className="stat-icon orange">◷</div><div><p>Recent readings</p><strong>{readings.length}</strong></div><small>Latest 500 records</small></article>
          <article className="stat-card"><div className="stat-icon purple">▤</div><div><p>Outstanding bills</p><strong>{bills.filter((bill) => bill.status === "unpaid").length}</strong></div><small>Awaiting payment</small></article>
        </section>

        <section className="content-grid">
          <article className="panel" id="meters">
            <div className="panel-heading"><div><p className="eyebrow">DEVICE NETWORK</p><h2>Meter readings</h2></div><span className="count-pill">{readings.length} records</span></div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Meter</th><th>Customer</th><th>Reading</th><th>Received</th></tr></thead>
                <tbody>
                  {readings.slice(0, 7).map((reading) => {
                    const meter = meters.find((item) => item.id === reading.meter_id);
                    return <tr key={reading.id}><td><span className="meter-code">{meter?.serial_number || `#${reading.meter_id}`}</span></td><td>{customerName(meter?.account_id)}</td><td className="reading-value">{reading.reading_m3.toFixed(2)} <span>m³</span></td><td>{new Date(reading.recorded_at).toLocaleString()}</td></tr>;
                  })}
                  {readings.length === 0 && <tr><td className="empty-row" colSpan="4">No readings received yet.</td></tr>}
                </tbody>
              </table>
            </div>
          </article>

          <article className="panel billing-panel" id="billing">
            <div className="panel-heading"><div><p className="eyebrow">REVENUE</p><h2>Recent bills</h2></div><span className="count-pill">{bills.length} total</span></div>
            <div className="bill-list">
              {bills.slice(0, 5).map((bill) => (
                <div className="bill-row" key={bill.id}>
                  <div className="bill-avatar">{customerName(bill.account_id).charAt(0)}</div>
                  <div className="bill-info"><strong>{customerName(bill.account_id)}</strong><small>{bill.usage_m3.toFixed(1)} m³ · {new Date(bill.issued_at).toLocaleDateString()}</small></div>
                  <div className="bill-amount">{money.format(bill.amount)}<small className={`status ${bill.status}`}>{bill.status}</small></div>
                </div>
              ))}
              {bills.length === 0 && <p className="empty-row">No bills generated yet.</p>}
            </div>
          </article>
        </section>

        <section className="panel generate-panel">
          <div className="panel-heading"><div><p className="eyebrow">BILLING ACTION</p><h2>Generate a bill</h2><p className="panel-help">Calculates consumption since the previous bill using the active tariff.</p></div></div>
          <div className="generate-controls">
            <select id="account-select" defaultValue="" aria-label="Choose account">
              <option value="" disabled>Select an account</option>
              {accounts.map((account) => <option value={account.id} key={account.id}>{account.account_number} · {customerName(account.id)}</option>)}
            </select>
            <button disabled={busy || accounts.length === 0} onClick={() => {
              const accountId = document.getElementById("account-select").value;
              if (accountId) generateBill(accountId);
            }}>{busy ? "Working…" : "Generate bill"} <span>→</span></button>
          </div>
          <p className="hint">A first bill needs two readings. Send another reading using the simulator or the API.</p>
        </section>
        <footer>DIS Smart Water <span>·</span> Metering &amp; billing platform</footer>
      </main>
    </div>
  );
}

export default App;
