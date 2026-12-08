import { useCallback, useEffect, useState } from "react";

const API = "/api/v1";
const PAGE_SIZE = 100;
const money = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" });

async function request(path, options = {}) {
  const token = sessionStorage.getItem("adminSessionToken");
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token && path !== "/admin-auth/login" ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = new Error(body.detail || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return null;
  return response.json();
}

function Icon({ name, size = 18 }) {
  const paths = {
    grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    users: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75",
    account: "M20 21V5a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v16M8 7h8M8 11h8M8 15h5M3 21h18",
    meter: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM12 6v6l4 2",
    reading: "M4 19V5M4 19h16M8 15l3-3 3 2 5-7",
    tariff: "M4 7h16M4 12h16M4 17h16M7 7v10M17 7v10",
    bill: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h6",
    payment: "M2 7h20M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM6 15h4",
    plus: "M12 5v14M5 12h14",
    search: "M21 21l-4.35-4.35M19 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
    refresh: "M20 6v5h-5M4 18v-5h5M18.5 9A7 7 0 0 0 6 6.5L4 11M5.5 15A7 7 0 0 0 18 17.5l2-4.5",
    close: "M18 6 6 18M6 6l12 12",
    check: "M20 6 9 17l-5-5",
    arrow: "M5 12h14M13 6l6 6-6 6",
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {paths[name]?.split("M").filter(Boolean).map((part, index) => <path d={`M${part}`} key={index} />)}
    </svg>
  );
}

function App() {
  const [adminToken, setAdminToken] = useState(() => sessionStorage.getItem("adminSessionToken") || "");
  const [adminUsername, setAdminUsername] = useState("");
  const [adminPassword, setAdminPassword] = useState("");
  const [page, setPage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [customers, setCustomers] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [meters, setMeters] = useState([]);
  const [readings, setReadings] = useState([]);
  const [tariffs, setTariffs] = useState([]);
  const [bills, setBills] = useState([]);
  const [payments, setPayments] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState({});
  const [query, setQuery] = useState("");
  const [modal, setModal] = useState(null);
  const [useTariffBlocks, setUseTariffBlocks] = useState(false);
  const [tariffBlocks, setTariffBlocks] = useState([
    { up_to_m3: "6", rate_per_m3: "1.5" },
    { up_to_m3: "20", rate_per_m3: "2" },
    { up_to_m3: "", rate_per_m3: "3" },
  ]);

  const refresh = useCallback(async () => {
    setError("");
    try {
      const [customerData, accountData, meterData, readingData, tariffData, billData, paymentData] = await Promise.all([
        request(`/customers?limit=${PAGE_SIZE}&offset=0`),
        request(`/accounts?limit=${PAGE_SIZE}&offset=0`),
        request(`/meters?limit=${PAGE_SIZE}&offset=0`),
        request(`/readings?limit=${PAGE_SIZE}&offset=0`),
        request(`/tariffs?limit=${PAGE_SIZE}&offset=0`),
        request(`/bills?limit=${PAGE_SIZE}&offset=0`),
        request(`/payments?limit=${PAGE_SIZE}&offset=0`),
      ]);
      setCustomers(customerData); setAccounts(accountData); setMeters(meterData);
      setReadings(readingData); setTariffs(tariffData); setBills(billData); setPayments(paymentData);
      setHasMore({
        customers: customerData.length === PAGE_SIZE,
        accounts: accountData.length === PAGE_SIZE,
        meters: meterData.length === PAGE_SIZE,
        readings: readingData.length === PAGE_SIZE,
        tariffs: tariffData.length === PAGE_SIZE,
        bills: billData.length === PAGE_SIZE,
        payments: paymentData.length === PAGE_SIZE,
      });
    } catch (err) {
      setError(err.message);
      if (err.status === 401) {
        sessionStorage.removeItem("adminSessionToken");
        setAdminToken("");
      }
    }
  }, []);

  useEffect(() => { if (adminToken) refresh(); }, [adminToken, refresh]);

  useEffect(() => {
    if (!adminToken || page !== "Overview") return undefined;
    const timer = setInterval(async () => {
      try {
        const latestReadings = await request(`/readings?limit=${PAGE_SIZE}&offset=0`);
        setReadings(latestReadings);
        setHasMore((current) => ({ ...current, readings: latestReadings.length === PAGE_SIZE }));
      } catch (err) {
        setError(err.message);
        if (err.status === 401) {
          sessionStorage.removeItem("adminSessionToken");
          setAdminToken("");
        }
      }
    }, 10_000);
    return () => clearInterval(timer);
  }, [adminToken, page]);

  async function signInAdmin(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await request("/admin-auth/login", {
        method: "POST",
        body: JSON.stringify({ username: adminUsername, password: adminPassword }),
      });
      sessionStorage.setItem("adminSessionToken", session.access_token);
      setAdminPassword("");
      setAdminToken(session.access_token);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function signOutAdmin() {
    try {
      await request("/admin-auth/logout", { method: "POST" });
    } catch (err) {
      setError(err.message);
    } finally {
      sessionStorage.removeItem("adminSessionToken");
      setAdminToken("");
    }
  }

  const customerName = useCallback((accountId) => {
    const account = accounts.find((item) => item.id === accountId);
    return customers.find((item) => item.id === account?.customer_id)?.full_name || `Account ${accountId}`;
  }, [accounts, customers]);

  const accountNumber = (accountId) => accounts.find((item) => item.id === accountId)?.account_number || `#${accountId}`;
  const meterSerial = (meterId) => meters.find((item) => item.id === meterId)?.serial_number || `Meter ${meterId}`;
  const unpaid = bills.filter((bill) => bill.status !== "paid");
  const paidByBill = payments.reduce((amounts, payment) => {
    amounts[payment.bill_id] = (amounts[payment.bill_id] || 0) + Number(payment.amount || 0);
    return amounts;
  }, {});
  const outstandingFor = (bill) => Math.max(Number(bill.amount || 0) - (paidByBill[bill.id] || 0), 0);
  const outstanding = bills.reduce((sum, bill) => sum + outstandingFor(bill), 0);

  const nav = [
    ["Overview", "grid"], ["Customers", "users"], ["Accounts", "account"],
    ["Meters", "meter"], ["Readings", "reading"], ["Tariffs", "tariff"], ["Bills", "bill"], ["Payments", "payment"],
  ];

  async function saveRecord(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form.entries());
    const numericKeys = ["customer_id", "account_id", "meter_id", "reading_m3", "rate_per_m3", "fixed_charge", "due_days", "bill_id", "amount"];
    numericKeys.forEach((key) => { if (values[key] !== undefined && values[key] !== "") values[key] = Number(values[key]); });
    if (modal === "tariff") {
      values.blocks = useTariffBlocks
        ? tariffBlocks.map((block) => ({
          up_to_m3: block.up_to_m3 === "" ? null : Number(block.up_to_m3),
          rate_per_m3: Number(block.rate_per_m3),
        }))
        : [];
    }
    if (modal === "payment") {
      values.channel = "cash";
      values.idempotency_key = values.reference.trim();
    }
    try {
      if (modal === "customer") await request("/customers", { method: "POST", body: JSON.stringify(values) });
      if (modal === "account") await request("/accounts", { method: "POST", body: JSON.stringify(values) });
      if (modal === "meter") await request("/meters", { method: "POST", body: JSON.stringify(values) });
      if (modal === "reading") await request("/readings", { method: "POST", body: JSON.stringify(values) });
      if (modal === "tariff") await request("/tariffs", { method: "POST", body: JSON.stringify(values) });
      if (modal === "bill") await request("/bills/generate", { method: "POST", body: JSON.stringify(values) });
      if (modal === "payment") await request("/payments", { method: "POST", body: JSON.stringify(values) });
      await refresh();
      setModal(null);
      setNotice(modal === "bill" ? "Bill generated successfully" : modal === "payment" ? "Cash payment recorded successfully" : "Record created successfully");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function loadMore(resource, rows, setRows) {
    setLoadingMore(true);
    setError("");
    try {
      const nextRows = await request(`/${resource}?limit=${PAGE_SIZE}&offset=${rows.length}`);
      setRows((currentRows) => [...currentRows, ...nextRows]);
      setHasMore((current) => ({ ...current, [resource]: nextRows.length === PAGE_SIZE }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingMore(false);
    }
  }

  const filtered = (rows) => {
    const term = query.trim().toLowerCase();
    if (!term) return rows;
    return rows.filter((row) => Object.values(row).some((value) => String(value ?? "").toLowerCase().includes(term)));
  };

  const modalTitles = { customer: "New customer", account: "New account", meter: "Register meter", reading: "Add reading", tariff: "Create tariff", bill: "Generate bill", payment: "Record cash payment" };
  const addLabel = page === "Bills" ? "Generate bill" : page === "Payments" ? "Record payment" : page === "Meters" ? "Add meter" : `Add ${page.slice(0, -1).toLowerCase()}`;

  function openAdd() {
    const map = { Customers: "customer", Accounts: "account", Meters: "meter", Readings: "reading", Tariffs: "tariff", Bills: "bill", Payments: "payment" };
    if (page === "Tariffs") {
      setUseTariffBlocks(false);
      setTariffBlocks([
        { up_to_m3: "6", rate_per_m3: "1.5" },
        { up_to_m3: "20", rate_per_m3: "2" },
        { up_to_m3: "", rate_per_m3: "3" },
      ]);
    }
    setModal(map[page]);
  }

  function updateTariffBlock(index, field, value) {
    setTariffBlocks((blocks) => blocks.map((block, blockIndex) => (
      blockIndex === index ? { ...block, [field]: value } : block
    )));
  }

  function addTariffBlock() {
    setTariffBlocks((blocks) => {
      const next = blocks.map((block) => ({ ...block }));
      if (next.length) {
        const existingLimits = next.slice(0, -1).map((block) => Number(block.up_to_m3) || 0);
        const nextLimit = Math.max(0, ...existingLimits) + 10;
        next[next.length - 1].up_to_m3 = String(nextLimit);
      }
      next.push({ up_to_m3: "", rate_per_m3: "" });
      return next;
    });
  }

  function removeTariffBlock(index) {
    setTariffBlocks((blocks) => {
      if (blocks.length <= 1) return blocks;
      const next = blocks.filter((_, blockIndex) => blockIndex !== index);
      next[next.length - 1].up_to_m3 = "";
      return next;
    });
  }

  function Status({ value }) {
    return <span className={`status status-${String(value).toLowerCase()}`}><span />{value}</span>;
  }

  function Table({ resource, rows, setRows, columns, renderRow }) {
    const visibleRows = filtered(rows);
    return (
      <div className="table-card">
        <div className="table-scroll">
          <table>
            <thead><tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
            <tbody>{visibleRows.map((row) => renderRow(row))}</tbody>
          </table>
        </div>
        {visibleRows.length === 0 && <div className="empty-state"><div className="empty-icon"><Icon name="search" /></div><strong>No records found</strong><span>Try a different search or add a new record.</span></div>}
        {hasMore[resource] && <div className="table-pagination"><span>Showing {rows.length} records</span><button className="secondary-button" disabled={loadingMore} onClick={() => loadMore(resource, rows, setRows)}>{loadingMore ? "Loading..." : "Load more"}</button></div>}
      </div>
    );
  }

  const date = (value) => value ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "—";
  const shortDate = (value) => value ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value)) : "—";

  function Overview() {
    const latestMeterId = readings[0]?.meter_id;
    const trend = readings.filter((reading) => reading.meter_id === latestMeterId).slice(0, 8).reverse();
    const values = trend.map((reading) => Number(reading.reading_m3) || 0);
    const low = Math.min(...values);
    const high = Math.max(...values);
    const range = high - low || 1;
    const points = trend.map((reading, index) => ({
      reading,
      x: trend.length === 1 ? 320 : 24 + (index * 592) / (trend.length - 1),
      y: 120 - (((Number(reading.reading_m3) || 0) - low) / range) * 82,
    }));
    const latestRegister = readings[0] ? `${Number(readings[0].reading_m3).toFixed(1)} m³ latest register` : "Waiting for first reading";
    const readingCountDetail = `${latestRegister} · ${hasMore.readings ? `showing ${readings.length}` : `${readings.length} total`} records`;
    return (
      <>
        <section className="welcome-panel">
          <div className="welcome-copy">
            <span className="welcome-eyebrow"><span className="welcome-mark"><Icon name="grid" size={14} /></span> OPERATIONS OVERVIEW</span>
            <h2>Water operations,<br />all in one place.</h2>
            <p>Keep track of your meters, readings, billing and payments from a single workspace.</p>
            <div className="welcome-details">
              <span><Icon name="meter" size={15} /> {meters.length} registered {meters.length === 1 ? "meter" : "meters"}</span>
              <span><Icon name="reading" size={15} /> {readings.length} recent readings</span>
            </div>
          </div>
          <div className="quick-actions">
            <span className="quick-actions-title">QUICK ACTIONS</span>
            <button className="quick-action" onClick={() => { setPage("Readings"); setModal("reading"); }}>
              <span className="quick-action-icon"><Icon name="reading" /></span>
              <span><strong>Add a reading</strong><small>Record a meter update</small></span>
              <Icon name="arrow" size={17} />
            </button>
            <button className="quick-action" onClick={() => { setPage("Bills"); setModal("bill"); }}>
              <span className="quick-action-icon"><Icon name="bill" /></span>
              <span><strong>Generate a bill</strong><small>Start a billing cycle</small></span>
              <Icon name="arrow" size={17} />
            </button>
            <button className="quick-action" onClick={() => { setPage("Payments"); setModal("payment"); }}>
              <span className="quick-action-icon"><Icon name="payment" /></span>
              <span><strong>Record a payment</strong><small>Log a cash receipt</small></span>
              <Icon name="arrow" size={17} />
            </button>
          </div>
        </section>
        <div className="stats-grid">
          <Metric label="Customers" value={customers.length} detail={`${accounts.filter((a) => a.status === "active").length} active accounts`} icon="users" tone="blue" />
          <Metric label="Connected meters" value={meters.filter((meter) => meter.status === "active").length} detail={`${meters.length} meters total`} icon="meter" tone="cyan" />
          <Metric label="Meter readings" value={readings.length} detail={readingCountDetail} icon="reading" tone="violet" />
          <Metric label="Outstanding" value={money.format(outstanding)} detail={`${unpaid.length} unpaid bills`} icon="bill" tone="amber" />
        </div>
        <div className="overview-grid">
          <section className="panel chart-panel">
            <div className="panel-header"><div><span className="section-kicker">METER REGISTERS</span><h2>Register trend</h2></div><button className="text-button" onClick={() => setPage("Readings")}>All readings <Icon name="arrow" size={13} /></button></div>
            {trend.length ? <>
              <div className="chart-summary"><span className="meter-code">{meterSerial(latestMeterId)}</span><strong>{Number(readings[0].reading_m3).toFixed(2)} m³</strong><small>Range {low.toFixed(2)}–{high.toFixed(2)} m³</small></div>
              <div className="line-chart-wrap">
                <svg className="line-chart" viewBox="0 0 640 144" preserveAspectRatio="none" role="img" aria-label={`Recent register trend for ${meterSerial(latestMeterId)}`}>
                  {[34, 76, 118].map((y) => <line key={y} x1="20" x2="620" y1={y} y2={y} className="chart-gridline" />)}
                  {points.length > 1 && <polyline points={points.map((point) => `${point.x},${point.y}`).join(" ")} className="chart-line" />}
                  {points.map((point) => <circle key={point.reading.id} cx={point.x} cy={point.y} r="4" className="chart-point"><title>{`${Number(point.reading.reading_m3).toFixed(2)} m³`}</title></circle>)}
                </svg>
                <div className="chart-axis">
                  {trend.map((reading) => <span key={reading.id}>{new Date(reading.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>)}
                </div>
              </div>
            </> : <div className="chart-empty">No meter readings yet. Add one to start tracking activity.</div>}
          </section>
          <section className="panel activity-panel">
            <div className="panel-header"><div><span className="section-kicker">BILLING ACTIVITY</span><h2>Recent bills</h2></div><button className="text-button" onClick={() => setPage("Bills")}>View all <Icon name="arrow" size={13} /></button></div>
            <div className="activity-list">
              {bills.slice(0, 5).map((bill) => (
                <button className="activity-row" key={bill.id} onClick={() => setPage("Bills")}>
                  <span className="activity-avatar">{customerName(bill.account_id).charAt(0).toUpperCase()}</span>
                  <span className="activity-main"><strong>{customerName(bill.account_id)}</strong><small>{accountNumber(bill.account_id)} · {bill.usage_m3.toFixed(2)} m³</small></span>
                  <span className="activity-value"><strong>{money.format(outstandingFor(bill) || bill.amount)}</strong><Status value={bill.status} /></span>
                </button>
              ))}
              {bills.length === 0 && <div className="activity-empty"><span className="activity-empty-icon"><Icon name="bill" size={21} /></span><strong>No bills yet</strong><span>Generate a bill to see your latest billing activity here.</span><button className="text-button" onClick={() => { setPage("Bills"); setModal("bill"); }}>Generate first bill <Icon name="arrow" size={13} /></button></div>}
            </div>
          </section>
        </div>
      </>
    );
  }

  function Metric({ label, value, detail, icon, tone }) {
    return <article className="metric-card"><div className={`metric-icon ${tone}`}><Icon name={icon} size={20} /></div><div><span>{label}</span><strong>{value}</strong><small>{detail}</small></div></article>;
  }

  function PageContent() {
    if (page === "Overview") return <Overview />;
    if (page === "Customers") return <Table resource="customers" setRows={setCustomers} columns={["ID", "Customer", "Email", "Phone"]} rows={customers} renderRow={(row) => <tr key={row.id}><td className="muted">#{row.id}</td><td><div className="primary-cell"><span className="avatar">{row.full_name.charAt(0)}</span><strong>{row.full_name}</strong></div></td><td>{row.email || "—"}</td><td>{row.phone || "—"}</td></tr>} />;
    if (page === "Accounts") return <Table resource="accounts" setRows={setAccounts} columns={["Account", "Customer", "Status"]} rows={accounts} renderRow={(row) => <tr key={row.id}><td><strong className="account-code">{row.account_number}</strong></td><td>{customerName(row.id)}</td><td><Status value={row.status} /></td></tr>} />;
    if (page === "Meters") return <Table resource="meters" setRows={setMeters} columns={["Serial number", "Account", "Status"]} rows={meters} renderRow={(row) => <tr key={row.id}><td><strong className="meter-code">{row.serial_number}</strong></td><td>{accountNumber(row.account_id)} · {customerName(row.account_id)}</td><td><Status value={row.status} /></td></tr>} />;
    if (page === "Readings") return <Table resource="readings" setRows={setReadings} columns={["Meter", "Customer", "Reading", "Source", "Recorded"]} rows={readings} renderRow={(row) => <tr key={row.id}><td><strong className="meter-code">{meterSerial(row.meter_id)}</strong></td><td>{customerName(meters.find((meter) => meter.id === row.meter_id)?.account_id)}</td><td><strong>{Number(row.reading_m3).toFixed(2)} m³</strong></td><td><span className="source-pill">{row.source}</span></td><td className="muted">{date(row.recorded_at)}</td></tr>} />;
    if (page === "Tariffs") return <Table resource="tariffs" setRows={setTariffs} columns={["Tariff", "Pricing", "Fixed charge", "Status"]} rows={tariffs} renderRow={(row) => <tr key={row.id}><td><strong>{row.name}</strong></td><td>{row.blocks?.length ? `Progressive · ${row.blocks.length} blocks` : `${money.format(row.rate_per_m3)} / m³ flat`}</td><td>{money.format(row.fixed_charge)}</td><td><Status value={row.status} /></td></tr>} />;
    if (page === "Payments") return <Table resource="payments" setRows={setPayments} columns={["Receipt", "Invoice", "Customer", "Amount", "Channel", "Recorded"]} rows={payments} renderRow={(row) => {
      const bill = bills.find((item) => item.id === row.bill_id);
      return <tr key={row.id}><td><strong>{row.reference}</strong></td><td>INV-{String(row.bill_id).padStart(5, "0")}</td><td>{bill ? customerName(bill.account_id) : "—"}</td><td><strong>{money.format(row.amount)}</strong></td><td><span className="source-pill">{row.channel}</span></td><td className="muted">{date(row.recorded_at)}</td></tr>;
    }} />;
    return <Table resource="bills" setRows={setBills} columns={["Invoice", "Customer", "Usage", "Amount", "Balance", "Issued", "Due", "Status"]} rows={bills} renderRow={(row) => <tr key={row.id}><td><strong>INV-{String(row.id).padStart(5, "0")}</strong></td><td>{customerName(row.account_id)}</td><td>{Number(row.usage_m3).toFixed(2)} m³</td><td><strong>{money.format(row.amount)}</strong></td><td>{money.format(outstandingFor(row))}</td><td className="muted">{shortDate(row.issued_at)}</td><td className="muted">{shortDate(row.due_date)}</td><td><Status value={row.status} /></td></tr>} />;
  }

  if (!adminToken) {
    return (
      <div className="portal-shell">
        <header className="portal-header">
          <div className="portal-brand"><span className="brand-icon">D</span><span><strong>DIS</strong> <em>Water</em></span></div>
          <span className="portal-header-label">ADMIN SIGN-IN</span>
        </header>
        {error && <div className="portal-alert" role="alert">{error}</div>}
        <main className="portal-auth">
          <span className="section-kicker">OPERATOR ACCESS</span>
          <h1>Admin sign-in</h1>
          <p>Sign in to manage customers, meters, readings, billing and payments.</p>
          <form onSubmit={signInAdmin} className="portal-form">
            <label className="field"><span>Username</span><input value={adminUsername} onChange={(event) => setAdminUsername(event.target.value)} autoComplete="username" required /></label>
            <label className="field"><span>Password</span><input type="password" value={adminPassword} onChange={(event) => setAdminPassword(event.target.value)} autoComplete="current-password" required /></label>
            <button className="primary-button" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
          </form>
          <p className="admin-setup-note">Configure ADMIN_USERNAME and ADMIN_PASSWORD in your local .env file. Use a password with at least 12 characters, then restart the app.</p>
        </main>
      </div>
    );
  }

  return (
    <div className={`app-shell ${sidebarOpen ? "" : "sidebar-collapsed"}`}>
      <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`} aria-hidden={!sidebarOpen}>
        <button className="brand" onClick={() => setPage("Overview")} aria-label="DIS Water home">
          <span className="brand-icon">D</span><span><strong>DIS</strong> <em>Water</em></span>
        </button>
        <button className="sidebar-toggle" type="button" onClick={() => setSidebarOpen(false)} aria-label="Close navigation">
          <span aria-hidden="true">‹</span>
        </button>
        <nav>
          <span className="nav-label">Management</span>
          {nav.map(([label, icon]) => <button key={label} className={`nav-item ${page === label ? "active" : ""}`} onClick={() => { setPage(label); setQuery(""); }}><Icon name={icon} /><span>{label}</span></button>)}
        </nav>
        <div className="system-status"><span className="live-dot" /><div><strong>System operational</strong><small>All services running</small></div></div>
      </aside>

      {!sidebarOpen && (
        <button className="sidebar-reopen" type="button" onClick={() => setSidebarOpen(true)} aria-label="Open navigation">
          <span aria-hidden="true">›</span>
        </button>
      )}

      <button className="mobile-nav-toggle" type="button" onClick={() => setSidebarOpen((open) => !open)} aria-label={sidebarOpen ? "Close navigation" : "Open navigation"}>
        {sidebarOpen ? "×" : "☰"}
      </button>

      <main className="main">
        <header className="topbar">
          <div><span className="page-kicker">Water management</span><h1>{page}</h1></div>
          <div className="top-actions">
            {page !== "Overview" && <div className="search-box"><Icon name="search" size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={`Search ${page.toLowerCase()}...`} /></div>}
            {page !== "Overview" && <button className="primary-button" onClick={openAdd}><Icon name="plus" size={16} />{addLabel}</button>}
            <button className="icon-button top-refresh" onClick={refresh} aria-label="Refresh data"><Icon name="refresh" size={17} /></button>
            <button className="secondary-button admin-signout" onClick={signOutAdmin}>Sign out</button>
          </div>
        </header>

        {error && <div className="alert error"><span>{error}</span><button onClick={() => setError("")}><Icon name="close" size={16} /></button></div>}
        {notice && <div className="alert success"><Icon name="check" size={17} /><span>{notice}</span><button onClick={() => setNotice("")}><Icon name="close" size={16} /></button></div>}
        <PageContent />
      </main>

      {modal && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setModal(null); }}>
          <form className="modal" onSubmit={saveRecord}>
            <div className="modal-header"><div><span className="section-kicker">Create record</span><h2>{modalTitles[modal]}</h2></div><button type="button" className="icon-button" onClick={() => setModal(null)}><Icon name="close" /></button></div>
            <div className="form-grid">
              {modal === "customer" && <>
                <label className="field full"><span>Full name</span><input name="full_name" required placeholder="e.g. Alex Morgan" /></label>
                <label className="field"><span>Email</span><input name="email" type="email" placeholder="alex@example.com" /></label>
                <label className="field"><span>Phone</span><input name="phone" placeholder="+1 555 000 000" /></label>
              </>}
              {modal === "account" && <>
                <label className="field full"><span>Account number</span><input name="account_number" required placeholder="ACC-1001" /></label>
                <label className="field full"><span>Customer</span><select name="customer_id" required><option value="">Select customer</option>{customers.map((customer) => <option value={customer.id} key={customer.id}>{customer.full_name}</option>)}</select></label>
                <label className="field full"><span>Status</span><select name="status"><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
              </>}
              {modal === "meter" && <>
                <label className="field full"><span>Serial number</span><input name="serial_number" required placeholder="WM-1001" /></label>
                <label className="field full"><span>Account</span><select name="account_id" required><option value="">Select account</option>{accounts.map((account) => <option value={account.id} key={account.id}>{account.account_number} · {customerName(account.id)}</option>)}</select></label>
                <label className="field full"><span>Status</span><select name="status"><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
              </>}
              {modal === "reading" && <>
                <label className="field full"><span>Meter</span><select name="meter_id" required><option value="">Select meter</option>{meters.map((meter) => <option value={meter.id} key={meter.id}>{meter.serial_number}</option>)}</select></label>
                <label className="field"><span>Reading (m³)</span><input name="reading_m3" type="number" min="0" step="0.01" required placeholder="0.00" /></label>
                <label className="field"><span>Source</span><select name="source"><option value="manual">Manual</option><option value="mqtt">MQTT</option><option value="import">Import</option></select></label>
              </>}
              {modal === "tariff" && <>
                <label className="field full"><span>Tariff name</span><input name="name" required placeholder="Standard residential" /></label>
                {!useTariffBlocks
                  ? <label className="field"><span>Flat rate per m³</span><input name="rate_per_m3" type="number" min="0" step="0.01" required placeholder="0.00" /></label>
                  : <input type="hidden" name="rate_per_m3" value="0" />}
                <label className="field"><span>Fixed charge</span><input name="fixed_charge" type="number" min="0" step="0.01" defaultValue="0" /></label>
                <label className="field full"><span>Status</span><select name="status"><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
                <label className="field full tariff-toggle"><input type="checkbox" checked={useTariffBlocks} onChange={(event) => setUseTariffBlocks(event.target.checked)} /><span>Use increasing block rates</span></label>
                {useTariffBlocks && <div className="tariff-blocks full">
                  {tariffBlocks.map((block, index) => <div className="tariff-block-row" key={index}>
                    <label className="field"><span>{index === tariffBlocks.length - 1 ? "Up to m³ (leave blank for no limit)" : "Block upper limit (m³)"}</span><input type="number" min="0.01" step="0.01" value={block.up_to_m3} onChange={(event) => updateTariffBlock(index, "up_to_m3", event.target.value)} placeholder="No upper limit" required={index !== tariffBlocks.length - 1} /></label>
                    <label className="field"><span>Rate per m³</span><input type="number" min="0" step="0.01" value={block.rate_per_m3} onChange={(event) => updateTariffBlock(index, "rate_per_m3", event.target.value)} required placeholder="0.00" /></label>
                    {tariffBlocks.length > 1 && <button type="button" className="remove-tier" onClick={() => removeTariffBlock(index)} aria-label={`Remove block ${index + 1}`}>×</button>}
                  </div>)}
                  <button type="button" className="text-button add-tier" onClick={addTariffBlock}>+ Add block</button>
                </div>}
              </>}
              {modal === "bill" && <>
                <label className="field full"><span>Account</span><select name="account_id" required><option value="">Select account</option>{accounts.map((account) => <option value={account.id} key={account.id}>{account.account_number} · {customerName(account.id)}</option>)}</select></label>
                <label className="field full"><span>Payment due in</span><select name="due_days" defaultValue="14"><option value="7">7 days</option><option value="14">14 days</option><option value="30">30 days</option><option value="60">60 days</option></select></label>
              </>}
              {modal === "payment" && <>
                <label className="field full"><span>Unpaid bill</span><select name="bill_id" required defaultValue=""><option value="" disabled>Select bill</option>{bills.filter((bill) => outstandingFor(bill) > 0).map((bill) => <option value={bill.id} key={bill.id}>INV-{String(bill.id).padStart(5, "0")} · {customerName(bill.account_id)} · {money.format(outstandingFor(bill))} due</option>)}</select></label>
                <label className="field"><span>Amount received</span><input name="amount" type="number" min="0.01" step="0.01" required placeholder="0.00" /></label>
                <label className="field"><span>Cash receipt reference</span><input name="reference" required placeholder="CASH-0001" /></label>
                <p className="form-note full">Manual cash entry only. The receipt reference is also used to make retries safe.</p>
              </>}
            </div>
            <div className="modal-footer"><button type="button" className="secondary-button" onClick={() => setModal(null)}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? "Saving..." : modal === "bill" ? "Generate bill" : "Create record"}</button></div>
          </form>
        </div>
      )}
    </div>
  );
}

export default App;
