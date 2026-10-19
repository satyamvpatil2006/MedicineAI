
import './App.css'

function App() {
  return (
    <div className="app">
      <header className="navbar">
        <a className="brand" href="#">
          <span className="brand-icon">✚</span>
          MedicineAI
        </a>

        <nav>
          <a href="#home">Home</a>
          <a href="#features">Features</a>
          <a href="#pharmacies">Nearby Pharmacies</a>
        </nav>

        <button className="nav-button">Get Started</button>
      </header>

      <main>
        <section className="hero" id="home">
          <div className="hero-content">
            <span className="eyebrow">
              YOUR SMART MEDICINE COMPANION
            </span>

            <h1>
              Your health deserves
              <br />
              <span>verified medicine.</span>
            </h1>

            <p>
              Verify your medicines, understand what you're taking,
              and find nearby pharmacies—all in one place.
            </p>

            <div className="hero-actions">
              <button
                className="primary-button"
                onClick={() => alert('Medicine scanning will be added next!')}
              >
                ✚ Verify a Medicine
              </button>

              <a className="secondary-button" href="#pharmacies">
                Find a Pharmacy →
              </a>
            </div>

            <div className="trust-note">
              <span>✓</span> Smarter checks. Better-informed decisions.
            </div>
          </div>

          <div className="hero-visual">
            <div className="visual-glow" />
            <div className="medicine-card">
              <div className="medical-symbol">✚</div>
              <span className="card-label">MEDICINE CHECK</span>
              <h3>Your medicine,</h3>
              <h3>your peace of mind.</h3>
              <div className="card-divider" />
              <div className="check-row">
                <span className="check-icon">✓</span>
                <div>
                  <strong>Medicine details</strong>
                  <small>Understand the label</small>
                </div>
              </div>
              <div className="check-row">
                <span className="check-icon">✓</span>
                <div>
                  <strong>Authenticity checks</strong>
                  <small>Review available information</small>
                </div>
              </div>
              <div className="card-footer">
                <span className="pulse-dot" />
                Built for safer medicine decisions
              </div>
            </div>
            <div className="floating-pill pill-one">Rx</div>
            <div className="floating-pill pill-two">✚</div>
          </div>
        </section>

        <section className="features" id="features">
          <div className="section-heading">
            <span className="eyebrow">WHAT YOU CAN DO</span>
            <h2>Medicine care, made simpler.</h2>
            <p>Helpful tools for your everyday medicine needs.</p>
          </div>

          <div className="feature-grid">
            <article className="feature-card">
              <span className="feature-icon mint">⌕</span>
              <h3>Verify Medicines</h3>
              <p>Start a medicine check and review the information available about its identity and label.</p>
              <a href="#home">Explore verification →</a>
            </article>

            <article className="feature-card" id="pharmacies">
              <span className="feature-icon blue">⌖</span>
              <h3>Nearby Pharmacies</h3>
              <p>Find pharmacies near you and check stock availability when connected data is available.</p>
              <a href="#pharmacies">Explore pharmacies →</a>
            </article>

            <article className="feature-card">
              <span className="feature-icon lavender">▤</span>
              <h3>Understand Your Medicine</h3>
              <p>Review medicine details in a clear, easy-to-understand format.</p>
              <a href="#features">Explore medicine details →</a>
            </article>
          </div>
        </section>
      </main>

      <footer>
        <a className="brand footer-brand" href="#home">
          <span className="brand-icon">✚</span>
          MedicineAI
        </a>
        <p>Helping you make more informed medicine decisions.</p>
        <span>MedicineAI · Project prototype</span>
      </footer>
    </div>
  )
}

export default App

