"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return <main className="fallback"><h1>Workspace unavailable</h1><p>The interface could not load. Try again.</p><button className="button" onClick={reset}>Try again</button></main>;
}
