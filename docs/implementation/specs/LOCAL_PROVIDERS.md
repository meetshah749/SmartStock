# Local providers and operations continuation

The user's4December extension adds actual provider validation and integration to
the remaining-phases batch. Keep the prior work and all acceptance fixes. Keys live
only in ignored backend/.env; SMTP stays disabled; Upstox token is pending approval.

1. Bounded opt-in live probes test Groq model/structured output, six Indian companies
   across Marketaux entity/news and each FMP feature endpoint. Sanitized evidence
   records endpoint/status/coverage/limits, never credential URLs or raw exceptions.
2. Reuse a bounded OpenAI-compatible client with429/5xx/network handling and strict
   validated structured outputs. Financial numbers always come from deterministic
   facts. Models may select cited source fields; they cannot author financial data.
3. Install private-use FinBERT dependencies, pin/download only safetensors/tokenizer
   files, hash assets, evaluate published human-labelled Indian financial headlines
   without invented labels. Document selection, ambiguity and domain/time limitations.
4. Add purged expanding walk-forward evaluation and optional LightGBM candidate to
   the offline pipeline. Require source rights as well as adjusted provenance.
   FMP's current AI terms disallow training/evaluation; reject it for model datasets.
5. Activate fundamentals only if actual Indian endpoints and required normalization
   metadata pass. Otherwise preserve explicit unavailable results and authorized imports.
6. Prepare Windows-compatible local scheduling with persisted execution claims,
   retries/backoff, duplicate prevention, owner-scoped tasks and sanitized logs.
   No SMTP jobs, cloud services or silent startup. Never execute app-data writes
   against the existing development DB before the specifically requested approval.
7. Review migrations using isolated SQLite/PostgreSQL, produce backup/recovery plan,
   and retain existing unmanaged DB unchanged. Upstox contract/stream tests continue
   independently; no token bypass or market/model fixture substitution.
