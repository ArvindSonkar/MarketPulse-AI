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
reconciliation. P2-T03 grants no paid permission and adds no Groww/OpenAI adapter.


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
