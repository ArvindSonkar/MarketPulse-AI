import type { ReactNode } from "react";
export function DashboardShell({ children }: { children: ReactNode }) {
  return <div className="app-shell">
    <a className="skip-link" href="#main">Skip to content</a>
    <aside className="sidebar">
      <a className="brand" href="#overview" aria-label="MarketPulse AI overview"><span className="brand-mark" aria-hidden="true">M<span>↗</span></span><span>MarketPulse<span className="brand-sub">AI RESEARCH WORKSPACE</span></span></a>
      <p className="nav-caption">WORKSPACE</p>
      <nav aria-label="Dashboard sections">
        <a className="nav-active" href="#overview" aria-current="page"><span aria-hidden="true">◇</span> Overview</a>
        <a href="#research"><span aria-hidden="true">◇</span> Research outlook</a>
        <a href="#foundation"><span aria-hidden="true">◇</span> Workspace status</a>
      </nav>
      <div className="sidebar-note"><span className="small-label">BUILT FOR RESEARCH</span><p>Understand the market.<br />Keep the evidence.</p><span className="mode-tag">Free mode · No paid services</span></div>
      <div className="sidebar-bottom"><span className="mini-logo">MP</span><div>Local workspace<small>Foundation preview</small></div></div>
    </aside>
    <div className="main-column"><header className="topbar"><span>Workspace <span className="breadcrumb">/ Overview</span></span><span className="preview-label">Foundation preview</span></header>{children}</div>
  </div>;
}
