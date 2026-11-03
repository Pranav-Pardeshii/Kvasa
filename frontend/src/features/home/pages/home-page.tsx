export function HomePage() {
  return (
    <main className="page-shell">
      <section className="hero" aria-labelledby="page-title">
        <p className="eyebrow">Full-stack foundation</p>
        <h1 id="page-title">Your next product starts here.</h1>
        <p className="description">
          A clean React application connected to a FastAPI backend and PostgreSQL. Product features
          belong in focused modules; optional infrastructure is added only when needed.
        </p>
        <div className="status-list" aria-label="Foundation components">
          <span>React + TypeScript</span>
          <span>FastAPI</span>
          <span>PostgreSQL</span>
        </div>
      </section>
    </main>
  );
}
