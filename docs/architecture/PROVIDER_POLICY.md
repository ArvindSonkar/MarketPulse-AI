# Provider policy review

Reviewed 2026-12-23 using official documentation only. No provider API calls were made.
Offline fixtures establish implementation behavior, not live compatibility or entitlements.
All live integrations remain disabled pending explicit deployment review.

| Source | Verified documentation | Permitted implementation and limits |
| --- | --- | --- |
| Alpha Vantage | [API](https://www.alphavantage.co/documentation/), [terms](https://www.alphavantage.co/terms_of_service/), [support](https://www.alphavantage.co/support/) | Compact daily unadjusted history is documented for free keys; full history requires premium. Standard license is personal/non-commercial unless agreed otherwise. Intended project use/redistribution entitlement is unverified: disabled. BSE example does not establish complete NSE/BSE/Nifty 500 coverage. No real-time claim. |
| GDELT | [Terms](https://gdeltproject.org/about.html), [DOC 2 API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) | Dataset reuse is permitted with GDELT citation/link. Article-list metadata only; this does not license publisher full text/images. DOC search window is limited, not a historical archive guarantee. Numeric quota is not established from official references; throttling is a conservative local policy, not a quota assertion. |
| RSS/Atom | [Le Monde official feed policy](https://www.lemonde.fr/en/about-us/article/2026/03/27/le-monde-rss-feeds_6751860_115.html) | Personal/non-professional/non-collective restrictions demonstrate that public feed availability is insufficient. No publisher approved for this application's use. Feed integrations disabled until exact URL, permission, attribution and retention are reviewed. Metadata only; never fetch linked full text. |
| Ollama | [Generate](https://docs.ollama.com/api/generate), [Embed](https://docs.ollama.com/api/embed), [Local FAQ](https://docs.ollama.com/faq) | Local generate/embed interfaces documented. Use nonstreaming generation and nontruncating embeddings. No pulls, cloud fallback or model substitution. Installed model license/digest and cloud-disabled server configuration require operator verification before use. No model license or installation assumed. |

Publication timestamps and GDELT discovery timestamps are not proof of historical availability.
Observation/retrieval use actual collection time; a later fetch cannot backdate knowledge.
Unknown fields remain missing. Synthetic data must be marked by the injected test source.
Model output is untrusted text, never executable commands or trading instructions.

Production paid activation remains blocked on durable shared budget enforcement and billing
reconciliation and crash recovery. P2-T04 adds optional offline-tested Groww/OpenAI adapters;
it grants no live permission or activation.


## Operational prerequisites and quota policy

Alpha Vantage support documents 25 requests/day for standard free access; verified project
exceptions are not assumed. Use one shared transport per credential and a request allowance
no larger than the remaining daily quota. Default transport allowance is 25 total attempts,
including failures/retries, with no automatic reset. Restarting/constructing another instance
must not replenish a source quota; account for usage elsewhere before any authorized live run.
Five-second spacing is a conservative local default, not a verified universal provider quota.

Alpha Vantage requests preserve only safe normalized results, not sensitive raw error payloads;
review provider wrapper guidance before public redistribution. No claim of unrestricted
market-data redistribution or fully operational market integration is made.

Ollama activation requires operator verification of the installed model, its license/version,
and server-local-only mode (`OLLAMA_NO_CLOUD=1` or documented equivalent). A loopback URL
alone does not prove a server cannot proxy cloud models. The adapter requires an explicit
local-model verification flag and the sender also rejects cloud-named models. No installation,
model/server request or environment change was made in this task.

RSS has no approved publisher list. Permission references are trusted composition inputs,
not evidence of a license by themselves. Keep feed bindings disabled until exact publisher
terms, attribution, metadata retention and intended use are documented. The unanswered
intended-use clarification is not treated as authorization. Live smoke checks require a
separate user authorization; offline task completion does not remove these restrictions.

## Paid provider review - 2026-12-23

Official documentation research only; no authenticated/provider requests. Findings below
describe published contracts, not this account's permissions or successful interoperability.
See [paid adapter architecture](PAID_ADAPTERS.md) for enforcement and operational blockers.

### OpenAI

- [Quickstart](https://developers.openai.com/api/docs/quickstart) and
  [Responses create](https://developers.openai.com/api/reference/python/resources/responses/methods/create):
  bearer API-key authentication; POST /v1/responses supports text analysis and reports
  input/output/total token usage. Only a nonstreaming, stateless text request is implemented.
- [Model reference](https://developers.openai.com/api/docs/models/gpt-4.1-mini): reviewed
  snapshot gpt-4.1-mini-2025-04-14 is marked **deprecated**. Documented context 1,047,576
  and output maximum 32,768 tokens; standard USD/million-token rates: input 0.40,
  cached input 0.10, output 1.60. Free tier unsupported; quotas depend on account tier.
  This is a reproducible offline contract only, not a currently deployable model assertion.
  Re-review model availability/deprecation and a versioned price record before live use;
  never silently replace it. Constructor accepts a model identifier but unreviewed models fail closed.
- [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs):
  Responses text.format supports strict json_schema. Completed status, expected model,
  one assistant text message and application summary schema are checked. Refusals,
  incomplete responses, tool messages and invalid usage fail safely.
- [Pricing](https://developers.openai.com/api/docs/pricing): pricing varies by model,
  service tier, cached input and additional tool/modalities. Implementation permits only
  standard text, no tools, no batch/flex/priority/media. No caching discount assumed.
  Explicit expiring all-in INR/USD ceiling must cover currency conversion, fees and taxes;
  synthetic test conversion is not a market rate. Reported usage is not an invoice.
- [Errors](https://developers.openai.com/api/docs/guides/error-codes): authentication,
  permission, quota/rate and server failures are distinct. The adapter never retries,
  including 429/5xx/timeouts; it retains the reservation on ambiguous billing.
- [Data controls](https://developers.openai.com/api/docs/guides/your-data): API data is
  not used for training by default absent opt-in. Default abuse-monitoring retention may
  be up to 30 days; store:false does not promise zero retention. Zero Data Retention needs
  provider approval. Do not send private financial/account data without a separate review.
- [Services agreement](https://openai.com/policies/services-agreement/) reviewed as the
  applicable business/API terms (effective January 1, 2026). API access does not establish
  rights to submit third-party publisher content; source licenses still apply.

### Groww

- [cURL introduction/authentication/limits](https://groww.in/trade-api/docs/curl):
  bearer access tokens expire daily at 6 AM; API-key/secret flows require daily approval.
  No login, credential generation or refresh is implemented. Explicit expiry is required.
  No verified read-only token scope was found; code endpoint isolation does not constrain
  the credential's powers in another application. Live data quota is shared across its
  endpoints: documented 10 requests/sec and 300/min. Local one/sec rejects excess and
  does not replace account-wide quota accounting.
- [Live data](https://groww.in/trade-api/docs/curl/live-data): only GET
  /v1/live-data/quote, CASH, explicit reviewed NSE/BSE symbols, X-API-VERSION 1.0.
  Normalize INR last price, optional volume and epoch-millisecond last-trade timestamp.
  LTP/OHLC, derivatives and other endpoints are not implemented. A quote's event timestamp
  does not prove delivery latency, historical availability or full index coverage.
- [Product plans](https://groww.in/trade-api) advertise INR 499/month plus taxes;
  [official introduction](https://groww.in/blog/api-trading-on-groww) describes trial
  exclusions for live data/backtesting. Published plan descriptions differ; actual account
  subscription, charges and data entitlements remain unresolved. No zero-cost trial or
  invented per-request charge is assumed. A positive approved subscription allocation and
  billing reference are required; paid subscription purchase is outside this implementation.
- [Historical data](https://groww.in/trade-api/docs/curl/historical-data) marks the old
  historical endpoint deprecated; [changelog](https://groww.in/trade-api/docs/curl/changelog)
  describes newer historical coverage differing from marketing claims. History/backtesting
  remains disabled until the endpoint, instrument coverage and plan rights are separately reviewed.
- [Terms](https://groww.in/pages/terms-and-conditions-groww): no project-specific exchange
  entitlement, automation/retention or redistribution permission has been established.
  Explicit reviewed permission and billing references are trusted operator inputs, not
  evidence of a license themselves. Keep Groww unbound and disabled pending resolution.

Production paid activation additionally requires durable shared budget/quotas, crash recovery,
billing reconciliation, validated credential scope and separately authorized live smoke tests.
Alpha Vantage/RSS restrictions and Ollama installation/license limitations above remain unchanged.
