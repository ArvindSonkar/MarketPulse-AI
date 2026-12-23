# Free adapter architecture and recovery

P2-T03 supplies offline-validated adapters and a reusable HTTP sender; no application route,
startup hook, worker or default configuration activates them. Provider permission/model
verification remains mandatory before live composition. See [policy](PROVIDER_POLICY.md)
and [engineering standards](../development/ENGINEERING_STANDARDS.md).

## Composition

Inject clock, FreeTransport and permission/configuration into each adapter. HttpSender owns
its reusable HTTP connection pool and must be closed with await sender.aclose() in a finally
block. Use one shared FreeTransport per source/credential; configure TransportPolicy centrally
for timeout, spacing, retry count, byte cap and remaining request allowance. Concurrent calls
are rejected with rate_limited instead of building an unbounded queue. Test senders are
injected and explicitly synthetic; the HTTP sender has no synthetic fixture fallback.

Use existing ProviderFactory/CapabilityRegistry with Binding(market=market_adapter),
Binding(news=gdelt_or_rss_adapter), and Binding(analysis=analysis_client, embeddings=embedding_client).
Registry identities are exported by each module: free, gdelt_rss, ollama. Analysis and embedding
clients may have separate explicit model names/dimensions. The news selector selects an
explicitly composed GDELT or RSS binding; it does not automatically aggregate/fallback.
collect() returns bounded deduplicated news records; the existing single-envelope news()
protocol returns the first record and reports unavailable on an empty result.

Normalized metadata adds optional source URL/language/domain and market exchange/symbol,
session date, price basis and frequency. Existing constructor defaults and protocol signatures
remain compatible. Deploy readers/writers together: strict older wire readers reject newly
added fields. There are no deployed external consumers to migrate in this task.

## Time and data semantics

Observation/retrieval use the injected aware collection clock, never publication time.
GDELT seendate is discovery metadata, not guaranteed publication or historical availability.
RSS without a date retains unknown event time. Daily market records have a session date;
no session-close timestamp is invented. Only dates strictly before the request UTC date
are selected conservatively. Historical fetches obtained after a cutoff remain ineligible
under the existing factory point-in-time guard. No historical availability is fabricated.
Market data is unadjusted daily close, never live prices. Symbol/exchange/currency mappings
require review; no complete NSE/BSE/Nifty 500 mapping is shipped. Missing/invalid values are
explicit errors; legitimate zero is retained. No predictions, trading or full-text storage.

## Transport and security

Only fixed GDELT/Alpha endpoints, exact approved feed URLs and loopback Ollama are routable.
Public DNS answers must all be globally routable and the selected IP is pinned for the actual
connection with original Host/SNI for certificate checking. All redirects, compressed bodies,
proxy environment settings and unexpected operations are denied. Streamed body limits and
overall deadlines bound response handling. XML DTDs/entities are rejected, including UTF-16;
feed types, node/item counts and metadata lengths are bounded. Article links are metadata,
never fetched. Pydantic schemas reject malformed JSON and nonfinite embeddings.

The sender bypasses HTTP client request logging (which could reveal API keys in query URLs)
and uses its transport directly. Do not enable low-level transport wire tracing in production.
Our structured provider.request event records operation, correlation ID, latency and safe
outcome only; no URLs, headers, keys, prompts or response bodies. Errors retain stable P2-T01
categories and exclude sensitive exception contexts. Preserve cancellation and close responses.

Retries apply only to free idempotent requests and selected transient statuses (429/502/503/504),
timeouts/network failures. Respect seconds/date Retry-After, bounded delays and jitter. Permanent
failures are not retried. Ollama requests are never retried automatically; no pulls, substitutions,
paid fallback or paid dispatch. Request allowance includes retries and never resets automatically.
No caching/persistence added; shared version-aware caching and incremental collection are future
optimizations requiring freshness/point-in-time tests, not unmeasured performance claims.

## Troubleshooting

- permission_denied: inspect documented permission, URL allowlist or local-model verification;
  do not enable flags to bypass licensing or cloud restrictions.
- unavailable for Ollama: verify the local server and exact installed model manually. A missing
  model/404 never triggers installation. Obtain separate approval for any model download.
- rate_limited: check remaining allowance and Retry-After; stop the run instead of constructing
  a new transport to reset quota. No upgrade to paid.
- timeout/unavailable: inspect safe operation/latency fields and approved network/service health.
- malformed_response: check schema/model/dimensions, response limits or rejected XML/redirects;
  use sanitized synthetic reproductions, never raw sensitive response logs.
- unsupported_capability: configure a reviewed supported symbol/operation, never guess coverage.

## Validation boundary

Deterministic tests cover adapters and injected MockTransport; no DNS/provider/model calls.
TLS/SNI and current live provider schema interoperability require separately authorized smoke
verification. httpx2 was already locked/installed; moved from development to runtime dependency
without changing any package versions/artifact hashes. Offline uv lock --check passed.
