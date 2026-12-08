function Landing() {
  return (
    <div className="landing-shell">
      <header className="landing-header">
        <div className="landing-brand">
          <span className="brand-icon">D</span>
          <span><strong>DIS</strong> <em>Water</em></span>
        </div>
        <span className="landing-header-label">SMART WATER SERVICES</span>
      </header>

      <main className="landing-content">
        <div className="landing-intro">
          <span className="section-kicker">DIS SMART WATER</span>
          <h1>How would you like<br />to continue?</h1>
          <p>Choose the space that matches your account.</p>
        </div>
        <div className="landing-choices">
          <a className="landing-choice admin-choice" href="/admin">
            <span className="landing-choice-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z" />
              </svg>
            </span>
            <span className="landing-choice-kicker">FOR OPERATORS</span>
            <strong>Admin dashboard</strong>
            <span className="landing-choice-description">Manage customers, meters, readings, billing and payments.</span>
            <span className="landing-choice-action">Continue to admin <span aria-hidden="true">→</span></span>
          </a>
          <a className="landing-choice customer-choice" href="/portal">
            <span className="landing-choice-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
            </span>
            <span className="landing-choice-kicker">FOR CUSTOMERS</span>
            <strong>Customer portal</strong>
            <span className="landing-choice-description">View your water account, meter readings, bills and payments.</span>
            <span className="landing-choice-action">Continue to customer portal <span aria-hidden="true">→</span></span>
          </a>
        </div>
        <p className="landing-footer">Your account information is available after you sign in.</p>
      </main>
    </div>
  );
}

export default Landing;
