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

function Icon({ name, size = 18 }) {
  const paths = {
    drop: <path d="M12 3.5C10.1 6.6 6.5 10.4 6.5 14.4a5.5 5.5 0 0 0 11 0c0-4-3.6-7.8-5.5-10.9Z" />,
    meter: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    bill: <><path d="M14 2H6a2 2 0 0 0-2 2v16l3-1.8L10 20l3-1.8 3 1.8 4-2V8z" /><path d="M14 2v6h6M8 12h8M8 15h5" /></>,
    wallet: <><rect x="3" y="6" width="18" height="14" rx="2" /><path d="M3 9h18M16 14h2" /><path d="M6 6V4a1 1 0 0 1 1-1h11" /></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.5 9A7 7 0 0 1 18 6l2 2M18.5 15A7 7 0 0 1 6 18l-2-2" /></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3" /><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {paths[name]}
    </svg>
  );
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
  const [loading, setLoading] = useState(Boolean(token));

  const loadOverview = useCallback(async (accessToken) => {
    setLoading(true);
    try {
      const data = await request("/overview", accessToken);
      setOverview(data);
      setError("");
    } catch (requestError) {
      if (requestError.message.toLowerCase().includes("session")) {
        sessionStorage.removeItem("customerPortalToken");
        setToken("");
      }
      setError(requestError.message);
    } finally {
      setLoading(false);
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

  if (!token) {
    return (
      <div className="customer-auth-page">
        <header className="customer-public-header">
          <div className="customer-logo">
            <span className="customer-logo-mark"><Icon name="drop" size={21} /></span>
            <span className="customer-logo-type"><strong>DIS</strong><span>WATER SERVICES</span></span>
          </div>
          <span className="customer-public-label">CUSTOMER PORTAL</span>
        </header>
        <main className="customer-auth-layout">
          <section className="customer-auth-story">
            <div className="customer-story-content">
              <span className="customer-overline"><span /> YOUR WATER, IN VIEW</span>
              <h1>A clearer view<br />of your water account.</h1>
              <p>Keep track of your service, meter readings and bills, all in one secure place.</p>
              <div className="customer-story-points">
                <span><Icon name="bill" size={16} /> Bills and balances</span>
                <span><Icon name="meter" size={16} /> Meter reading history</span>
              </div>
            </div>
            <div className="customer-water-art" aria-hidden="true">
              <span className="customer-water-orbit orbit-one" />
              <span className="customer-water-orbit orbit-two" />
              <span className="customer-water-orbit orbit-three" />
              <span className="customer-water-drop"><Icon name="drop" size={62} /></span>
            </div>
            <div className="customer-story-foot"><Icon name="shield" size={15} /> Private access to your customer account</div>
          </section>

          <section className="customer-auth-panel">
            <div className="customer-auth-card">
              <div className="customer-auth-heading">
                <span className="customer-auth-icon"><Icon name={mode === "setup" ? "shield" : "drop"} size={20} /></span>
                <span className="customer-auth-kicker">{mode === "setup" ? "GETTING STARTED" : "WELCOME BACK"}</span>
              </div>
              <h2>{mode === "setup" ? "Activate your access" : "Sign in to your account"}</h2>
              <p>{mode === "setup"
                ? "Enter the one-time code from your water service provider."
                : "Use your registered email and password to continue."}</p>

              {error && <div className="customer-form-error" role="alert">{error}</div>}

              <form onSubmit={submit} className="customer-auth-form">
                {mode === "setup"
                  ? <label className="customer-input-field"><span>Activation code</span><input value={activationCode} onChange={(event) => setActivationCode(event.target.value)} autoComplete="one-time-code" placeholder="Enter your one-time code" required /></label>
                  : <label className="customer-input-field"><span>Email address</span><input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" placeholder="you@example.com" required /></label>}
                <label className="customer-input-field"><span>Password</span><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === "setup" ? "new-password" : "current-password"} minLength={mode === "setup" ? 12 : 1} placeholder={mode === "setup" ? "At least 12 characters" : "Enter your password"} required /></label>
                {mode === "setup" && <span className="customer-input-hint">Use at least 12 characters. Keep your activation code private.</span>}
                <button className="customer-submit-button" disabled={busy}>
                  {busy ? "Please wait…" : mode === "setup" ? "Activate account" : "Sign in"}
                  {!busy && <Icon name="arrow" size={17} />}
                </button>
              </form>

              <div className="customer-auth-switch">
                <span>{mode === "setup" ? "Already have access?" : "New to the customer portal?"}</span>
                <button onClick={() => { setMode(mode === "setup" ? "login" : "setup"); setError(""); }}>
                  {mode === "setup" ? "Sign in" : "Activate your account"}
                </button>
              </div>
              <div className="customer-auth-security"><Icon name="shield" size={14} /> Your account information is private to you.</div>
            </div>
            <div className="customer-auth-copyright">DIS Water Services <span>·</span> Customer care</div>
          </section>
        </main>
      </div>
    );
  }

  if (loading || !overview) {
    return (
      <div className="customer-dashboard-shell">
        <header className="customer-dashboard-header">
          <div className="customer-logo"><span className="customer-logo-mark"><Icon name="drop" size={21} /></span><span className="customer-logo-type"><strong>DIS</strong><span>WATER SERVICES</span></span></div>
          <span className="customer-public-label">CUSTOMER PORTAL</span>
        </header>
        <main className="customer-dashboard-main">
          {loading
            ? <>
              <div className="customer-loading-title" />
              <div className="customer-loading-grid"><span /><span /><span /></div>
              <div className="customer-loading-card" />
            </>
            : <div className="customer-load-error" role="alert">
              <span className="customer-empty-icon"><Icon name="refresh" size={19} /></span>
              <strong>We couldn’t load your account</strong>
              <p>{error || "Please check your connection and try again."}</p>
              <div><button className="customer-submit-button" onClick={() => loadOverview(token)}>Try again</button><button className="customer-error-signout" onClick={logout}>Sign out</button></div>
            </div>}
        </main>
      </div>
    );
  }

  const totalBalance = overview.accounts.reduce((total, account) => total + Number(account.balance || 0), 0);
  const dueBills = overview.bills.filter((bill) => Number(bill.balance) > 0).length;
  const activeAccounts = overview.accounts.filter((account) => account.status === "active").length;
  const latestReading = overview.readings[0];

  return (
    <div className="customer-dashboard-shell">
      <header className="customer-dashboard-header">
        <div className="customer-logo"><span className="customer-logo-mark"><Icon name="drop" size={21} /></span><span className="customer-logo-type"><strong>DIS</strong><span>WATER SERVICES</span></span></div>
        <div className="customer-dashboard-tools">
          <span className="customer-header-account"><span className="customer-online-dot" /> Customer portal</span>
          <button className="customer-icon-button" onClick={() => loadOverview(token)} aria-label="Refresh account information" disabled={loading}><Icon name="refresh" size={17} /></button>
          <button className="customer-signout" onClick={logout}><Icon name="logout" size={16} /><span>Sign out</span></button>
        </div>
      </header>

      <main className="customer-dashboard-main">
        {error && <div className="customer-form-error customer-dashboard-error" role="alert">{error}</div>}
        <div className="customer-page-intro">
          <div><span className="customer-overline dark-overline">MY ACCOUNT <span className="customer-intro-divider">/</span> OVERVIEW</span><h1>Good to see you, {overview.customer.full_name.split(" ")[0]}.</h1><p>Here’s the latest on your water service.</p></div>
          <span className="customer-today"><Icon name="calendar" size={15} /> {date(new Date())}</span>
        </div>

        <section className="customer-welcome-panel">
          <div className="customer-welcome-copy">
            <span className="customer-welcome-eyebrow"><Icon name="drop" size={15} /> YOUR WATER AT A GLANCE</span>
            <h2>Everything connected<br />to your service.</h2>
            <p>View balances, bills and meter updates for your linked accounts.</p>
            <div className="customer-welcome-meta">
              <span><i className="customer-online-dot" /> {activeAccounts} active {activeAccounts === 1 ? "account" : "accounts"}</span>
              <span>{dueBills ? `${dueBills} bill${dueBills === 1 ? "" : "s"} need attention` : "No outstanding bills"}</span>
            </div>
          </div>
          <div className="customer-welcome-visual" aria-hidden="true">
            <div className="customer-visual-ring ring-a" />
            <div className="customer-visual-ring ring-b" />
            <div className="customer-visual-card"><span>Latest meter register</span><strong>{latestReading ? `${Number(latestReading.reading_m3).toFixed(2)} m³` : "Awaiting reading"}</strong><small>{latestReading ? date(latestReading.recorded_at) : "No reading available"}</small></div>
            <span className="customer-visual-drop"><Icon name="drop" size={37} /></span>
          </div>
        </section>

        <section className="customer-metric-grid" aria-label="Account summary">
          <article className="customer-metric-card">
            <span className="customer-metric-icon balance-icon"><Icon name="wallet" size={19} /></span>
            <span className="customer-metric-label">Total outstanding</span>
            <strong>{money.format(totalBalance)}</strong>
            <small>{dueBills ? `${dueBills} unpaid ${dueBills === 1 ? "bill" : "bills"}` : "You’re all caught up"}</small>
          </article>
          <article className="customer-metric-card">
            <span className="customer-metric-icon service-icon"><Icon name="meter" size={19} /></span>
            <span className="customer-metric-label">Active services</span>
            <strong>{activeAccounts}</strong>
            <small>{overview.accounts.length} linked {overview.accounts.length === 1 ? "account" : "accounts"}</small>
          </article>
          <article className="customer-metric-card">
            <span className="customer-metric-icon reading-icon"><Icon name="drop" size={19} /></span>
            <span className="customer-metric-label">Latest meter reading</span>
            <strong>{latestReading ? `${Number(latestReading.reading_m3).toFixed(2)} m³` : "—"}</strong>
            <small>{latestReading ? date(latestReading.recorded_at) : "No readings yet"}</small>
          </article>
        </section>

        <section className="customer-content-section">
          <div className="customer-section-heading"><div><span className="customer-section-eyebrow">YOUR SERVICE</span><h2>Linked accounts</h2></div><span className="customer-section-count">{overview.accounts.length} {overview.accounts.length === 1 ? "account" : "accounts"}</span></div>
          {overview.accounts.length ? (
            <div className="customer-account-grid">
              {overview.accounts.map((account) => (
                <article className="customer-account-card" key={account.id}>
                  <div className="customer-account-card-head">
                    <span className="customer-account-icon"><Icon name="drop" size={17} /></span>
                    <span className={`customer-account-status ${account.status === "active" ? "is-active" : "is-inactive"}`}><i />{account.status}</span>
                  </div>
                  <span className="customer-account-label">ACCOUNT NUMBER</span>
                  <strong className="customer-account-number">{account.account_number}</strong>
                  <div className="customer-account-details">
                    <div><span>Meter</span><strong>{account.meter_serial_number || "Not registered"}</strong></div>
                    <div><span>Outstanding balance</span><strong>{money.format(account.balance)}</strong></div>
                  </div>
                  <div className="customer-account-reading"><span>Latest register</span><strong>{account.latest_reading_m3 == null ? "No reading yet" : `${Number(account.latest_reading_m3).toFixed(2)} m³`}</strong></div>
                </article>
              ))}
            </div>
          ) : <div className="customer-empty-state"><span className="customer-empty-icon"><Icon name="meter" size={20} /></span><strong>No linked accounts yet</strong><p>Contact your water service provider to connect an account to your profile.</p></div>}
        </section>

        <section className="customer-content-section">
          <div className="customer-section-heading"><div><span className="customer-section-eyebrow">BILLING</span><h2>Recent bills</h2></div><span className="customer-section-count">{overview.bills.length} total</span></div>
          {overview.bills.length ? (
            <div className="customer-bill-table-wrap">
              <table className="customer-bill-table">
                <thead><tr><th>Invoice</th><th>Account</th><th>Usage</th><th>Amount</th><th>Balance due</th><th>Due date</th><th>Status</th></tr></thead>
                <tbody>{overview.bills.map((bill) => (
                  <tr key={bill.id}>
                    <td><span className="customer-invoice-id">INV-{String(bill.id).padStart(5, "0")}</span><small>Issued {date(bill.issued_at)}</small></td>
                    <td>{overview.accounts.find((account) => account.id === bill.account_id)?.account_number || "—"}</td>
                    <td>{Number(bill.usage_m3).toFixed(2)} m³</td>
                    <td>{money.format(bill.amount)}</td>
                    <td className="customer-bill-balance">{money.format(bill.balance)}</td>
                    <td>{date(bill.due_date)}</td>
                    <td><span className={`customer-bill-status ${Number(bill.balance) > 0 ? "bill-due" : "bill-paid"}`}><i />{Number(bill.balance) > 0 ? "Due" : "Paid"}</span></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          ) : <div className="customer-table-empty"><Icon name="bill" size={19} /><span>No bills are available yet.</span></div>}
          <div className="customer-payment-info"><span className="customer-payment-info-icon"><Icon name="wallet" size={16} /></span><span><strong>Need to make a payment?</strong> Online payments aren’t enabled yet. Contact your water service provider to pay or confirm a payment.</span></div>
        </section>

        <div className="customer-activity-grid">
          <section className="customer-content-section">
            <div className="customer-section-heading"><div><span className="customer-section-eyebrow">METER ACTIVITY</span><h2>Recent readings</h2></div></div>
            {overview.readings.length ? <div className="customer-activity-list">{overview.readings.slice(0, 6).map((reading, index) => (
              <div className="customer-activity-row" key={`${reading.meter_serial_number}-${reading.recorded_at}-${index}`}>
                <span className="customer-activity-icon"><Icon name="meter" size={16} /></span>
                <span className="customer-activity-main"><strong>{reading.account_number}</strong><small>{reading.meter_serial_number} · {date(reading.recorded_at)}</small></span>
                <strong className="customer-activity-value">{Number(reading.reading_m3).toFixed(2)} m³</strong>
              </div>
            ))}</div> : <div className="customer-compact-empty">Meter readings will appear here when available.</div>}
          </section>
          <section className="customer-content-section">
            <div className="customer-section-heading"><div><span className="customer-section-eyebrow">PAYMENT HISTORY</span><h2>Recent payments</h2></div></div>
            {overview.payments.length ? <div className="customer-activity-list">{overview.payments.slice(0, 6).map((payment) => (
              <div className="customer-activity-row" key={payment.reference}>
                <span className="customer-activity-icon payment-activity-icon"><Icon name="wallet" size={16} /></span>
                <span className="customer-activity-main"><strong>{payment.reference}</strong><small>INV-{String(payment.bill_id).padStart(5, "0")} · {date(payment.recorded_at)}</small></span>
                <strong className="customer-activity-value">{money.format(payment.amount)}</strong>
              </div>
            ))}</div> : <div className="customer-compact-empty">Recorded payments will appear here.</div>}
          </section>
        </div>
        <footer className="customer-dashboard-footer"><span>DIS Water Services</span><span>Customer account information is private to you.</span></footer>
      </main>
    </div>
  );
}

export default CustomerPortal;
