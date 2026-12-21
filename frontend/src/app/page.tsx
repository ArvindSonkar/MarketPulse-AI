import { DashboardShell } from "../components/dashboard-shell";
import { FeatureCard } from "../components/feature-card";
import { StatusPanel } from "../components/status-panel";
export default function Page() {
  return <DashboardShell><main id="main">
    <section className="page-heading" id="overview"><div><p className="eyebrow">YOUR RESEARCH WORKSPACE</p><h1>A clearer view starts here.</h1><p className="lead">One place for market context, evidence and research.<br className="desktop-break" /> Your workspace is taking shape.</p></div><span className="workspace-chip"><span aria-hidden="true">◇</span> NSE / BSE · Planned coverage</span></section>
    <StatusPanel />
    <section className="intro-banner"><div><span className="small-label">FOUNDATION PREVIEW</span><h2>The workspace is ready.<br />The research comes next.</h2><p>This preview connects to service health only. Prices, news and predictions will appear after their data and validation pipelines are implemented.</p><a href="#research" className="text-link">Explore planned capabilities <span aria-hidden="true">◇</span></a></div><div className="abstract-mark" aria-hidden="true"><span /><span /><span /><div>MP<span>RESEARCH, WITH CONTEXT.</span></div></div></section>
    <section id="research" aria-labelledby="research-title"><div className="section-heading"><div><p className="eyebrow">WHAT’S AHEAD</p><h2 id="research-title">Research outlook</h2></div><p>Planned capabilities · No live data</p></div>
      <div className="feature-grid">
        <FeatureCard id="market" index="01" title="Market universe" description="A consistent view of Indian equities, beginning with a versioned Nifty 500 universe." requirement="Requires verified security and market data" />
        <FeatureCard id="news" index="02" title="Global news context" description="Connect global events with relevant companies, sectors and the evidence behind them." requirement="Requires permitted news sources and ingestion" />
        <FeatureCard id="forecasts" index="03" title="Forecast research" description="Explore probabilities alongside their horizons, confidence and model provenance." requirement="Requires trained and validated models" />
        <FeatureCard id="evaluation" index="04" title="Outcome evaluation" description="Compare matured forecasts with observed outcomes and track model performance." requirement="Requires verified predictions and outcome labels" />
      </div>
    </section>
    <section className="foundation" id="foundation" aria-labelledby="foundation-title"><div><p className="eyebrow">WORKSPACE STATUS</p><h2 id="foundation-title">A foundation for evidence.</h2><p>Only the interface and backend service skeleton are available.</p></div><ul><li><span className="check" aria-hidden="true">✓</span> Dashboard shell <span>Available</span></li><li><span className="check" aria-hidden="true">✓</span> Service connectivity check <span>Available</span></li><li><span aria-hidden="true">◇</span> Market and research pipelines <span>Not implemented</span></li></ul></section>
    <footer className="page-footer"><span>MarketPulse AI · Foundation preview</span><span>No live market data. No real-money trading.</span></footer>
  </main></DashboardShell>;
}
