import { useCallback, useEffect, useState } from "react";

const API = "/api/v1/customer-portal";
const money = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" });
const date = (value) => value
  ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value))
  : "—";

async function request(path, token, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}

function CustomerPortal() {
  const [token, setToken] = useState(() => sessionStorage.getItem("customerPortalToken") || "");
  const [overview, setOverview] = useState(null);
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [activationCode, setActivationCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadOverview = useCallback(async (accessToken) => {
    try {
      const data = await request("/overview", accessToken);
      setOverview(data);
    } catch (requestError) {
      if (requestError.message.includes("session")) {
        sessionStorage.removeItem("customerPortalToken");
        setToken("");
      }
      setError(requestError.message);
    }
  }, []);

  useEffect(() => {
    if (token) loadOverview(token);
  }, [token, loadOverview]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await request(mode === "setup" ? "/setup" : "/login", "", {
        method: "POST",
        body: JSON.stringify(mode === "setup"
          ? { activation_code: activationCode.trim(), password }
          : { email: email.trim(), password }),
      });
      sessionStorage.setItem("customerPortalToken", session.access_token);
      setToken(session.access_token);
      setPassword("");
      setActivationCode("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    try {
      await request("/logout", token, { method: "POST" });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      sessionStorage.removeItem("customerPortalToken");
      setToken("");
      setOverview(null);
    }
  }

  return (
    <div className="portal-shell">
      <header className="portal-header">
        <div className="portal-brand">
          <span className="brand-icon">D</span><span><strong>DIS</strong> <em>Water</em></span>
        </div>
        <span className="portal-header-label">CUSTOMER PORTAL</span>
        {token && <button className="secondary-button" onClick={logout}>Sign out</button>}
      </header>

      {error && <div className="portal-alert" role="alert">{error}</div>}

      {!token ? (
        <main className="portal-auth">
          <span className="section-kicker">YOUR WATER ACCOUNT</span>
          <h1>{mode === "setup" ? "Set up your portal" : "Welcome back"}</h1>
          <p>{mode === "setup"
            ? "Use the one-time activation code provided by your water service provider."
            : "Sign in to see your account, meter readings and bills."}</p>
          <form onSubmit={submit} className="portal-form">
            {mode === "setup"
              ? <label className="field"><span>One-time activation code</span><input value={activationCode} onChange={(event) => setActivationCode(event.target.value)} autoComplete="one-time-code" required /></label>
              : <label className="field"><span>Email address</span><input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required /></label>}
            <label className="field"><span>Password</span><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === "setup" ? "new-password" : "current-password"} minLength={mode === "setup" ? 12 : 1} required /></label>
            {mode === "setup" && <small className="portal-help">Use at least 12 characters. Keep your activation code private.</small>}
            <button className="primary-button" disabled={busy}>{busy ? "Please wait…" : mode === "setup" ? "Activate portal" : "Sign in"}</button>
          </form>
          <button className="portal-mode" onClick={() => { setMode(mode === "setup" ? "login" : "setup"); setError(""); }}>
            {mode === "setup" ? "Already set up? Sign in" : "Have an activation code? Set up access"}
          </button>
        </main>
      ) : overview ? (
        <main className="portal-content">
          <section className="portal-welcome">
            <div><span className="section-kicker">CUSTOMER ACCOUNT</span><h1>Hello, {overview.customer.full_name}</h1><p>{overview.customer.email}</p></div>
            <button className="secondary-button" onClick={() => loadOverview(token)}>Refresh</button>
          </section>

          <section className="portal-section">
            <div className="portal-section-heading"><div><span className="section-kicker">SERVICE</span><h2>Your accounts</h2></div></div>
            <div className="portal-account-grid">
              {overview.accounts.map((account) => (
                <article className="portal-account" key={account.id}>
                  <div className="portal-account-top"><span className="section-kicker">ACCOUNT</span><strong>{account.account_number}</strong></div>
                  <span className="portal-balance-label">Outstanding balance</span>
                  <strong className="portal-balance">{money.format(account.balance)}</strong>
                  <div className="portal-account-meta"><span>{account.meter_serial_number ? `Meter ${account.meter_serial_number}` : "No meter registered"}</span><span>{account.status}</span></div>
                  <div className="portal-reading">
                    <span>Latest register</span>
                    <strong>{account.latest_reading_m3 == null ? "No reading yet" : `${Number(account.latest_reading_m3).toFixed(2)} m³`}</strong>
                    {account.latest_reading_at && <small>{date(account.latest_reading_at)}</small>}
                  </div>
                </article>
              ))}
              {overview.accounts.length === 0 && <p className="portal-empty">No accounts are linked to your customer profile yet.</p>}
            </div>
          </section>

          <section className="portal-section">
            <div className="portal-section-heading"><div><span className="section-kicker">BILLING</span><h2>Your bills</h2></div></div>
            {overview.bills.length ? <div className="portal-table-scroll"><table className="portal-table"><thead><tr><th>Invoice</th><th>Account</th><th>Usage</th><th>Amount</th><th>Balance</th><th>Due</th><th>Status</th></tr></thead><tbody>
              {overview.bills.map((bill) => (
                <tr key={bill.id}><td>INV-{String(bill.id).padStart(5, "0")}</td><td>{overview.accounts.find((account) => account.id === bill.account_id)?.account_number || "—"}</td><td>{Number(bill.usage_m3).toFixed(2)} m³</td><td>{money.format(bill.amount)}</td><td>{money.format(bill.balance)}</td><td>{date(bill.due_date)}</td><td><span className={`portal-status ${bill.balance > 0 ? "due" : "paid"}`}>{bill.balance > 0 ? "Due" : "Paid"}</span></td></tr>
              ))}
            </tbody></table></div> : <p className="portal-empty">No bills are available yet.</p>}
            <p className="portal-payment-note">Online payments are not enabled. Contact your water service provider to make or confirm a payment.</p>
          </section>

          <div className="portal-history-grid">
            <section className="portal-section">
              <div className="portal-section-heading"><div><span className="section-kicker">METER</span><h2>Recent readings</h2></div></div>
              {overview.readings.length ? <div className="portal-list">{overview.readings.slice(0, 8).map((reading, index) => (
                <div className="portal-list-row" key={`${reading.meter_serial_number}-${reading.recorded_at}-${index}`}><div><strong>{reading.account_number}</strong><small>{reading.meter_serial_number} · {date(reading.recorded_at)}</small></div><strong>{Number(reading.reading_m3).toFixed(2)} m³</strong></div>
              ))}</div> : <p className="portal-empty">No readings are available yet.</p>}
            </section>
            <section className="portal-section">
              <div className="portal-section-heading"><div><span className="section-kicker">RECEIPTS</span><h2>Payments</h2></div></div>
              {overview.payments.length ? <div className="portal-list">{overview.payments.slice(0, 8).map((payment) => (
                <div className="portal-list-row" key={payment.reference}><div><strong>{payment.reference}</strong><small>INV-{String(payment.bill_id).padStart(5, "0")} · {date(payment.recorded_at)}</small></div><strong>{money.format(payment.amount)}</strong></div>
              ))}</div> : <p className="portal-empty">No payments are recorded yet.</p>}
            </section>
          </div>
        </main>
      ) : <main className="portal-loading">Loading your account…</main>}
    </div>
  );
}

export default CustomerPortal;
