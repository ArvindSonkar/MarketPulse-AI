type Props = { id: string; index: string; title: string; description: string; requirement: string };
export function FeatureCard({ id, index, title, description, requirement }: Props) {
  return <article className="feature-card" id={id} aria-labelledby={`${id}-title`}>
    <div className="card-top"><span className="card-index" aria-hidden="true">{index}</span><span className="badge">Planned · unavailable</span></div>
    <h3 id={`${id}-title`}>{title}</h3><p>{description}</p>
    <div className="empty-state"><span aria-hidden="true">—</span><p>No data available</p></div>
    <div className="card-footer">{requirement}</div>
  </article>;
}
