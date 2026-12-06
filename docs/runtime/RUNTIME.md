# Persistent bounded trial runtime

Run from the harness checkout with its Python requirements installed. The production command requires a working Bubblewrap namespace profile; it probes that profile before any model call. API credentials belong in the host bridge environment, never the copied source or model prompt.

```sh
python -m harness.runtime init --config /absolute/config.json --state /absolute/new-state
python -m harness.runtime run --state /absolute/new-state
python -m harness.runtime status --state /absolute/new-state
python -m harness.runtime recover --state /absolute/new-state
python -m harness.runtime halo --state /absolute/new-state
```

Config is trusted operator input. No dynamic command comes from model output.

```json
{
  "repo": "/absolute/clean-source-repository",
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "model": "opencode/minimax-m3",
  "adapter": "opencode-v2-console",
  "provider_budget_confirmed": true,
  "scope": ["src/calculation.py"],
  "test_argv": ["/usr/bin/python3", "-m", "unittest", "discover"],
  "objective": "The configured acceptance tests pass after the scoped repair",
  "budget": {
    "tokens": 70000,
    "cost_usd": 1,
    "estimate_cost_usd": 0.75,
    "wall_time_s": 120
  },
  "output": "/absolute/new-result-directory",
  "completion_jev": false
}
```

Set `"domain_profile": "marketplace"` in operator config to add the bundled
marketplace checks to the executor's mandatory policy context. The profile is
versioned with Harness and included in the context policy digest. Use `objective`
for task-specific business rules and acceptance, `scope` for exact permitted files
and `test_argv` for the operator's verification command. Source repository text
cannot select a profile or extend permissions. The profile guides the agent.
The configured tests and existing LOW trial policy still govern acceptance.

The only built-in adapter is [OpenCode SDK 2.4.1](../../integrations/opencode-v2/README.md). Select `opencode-v2-fixture` for the generated synthetic trial, or `opencode-v2-console` for the explicit paid trial. Direct operator configs default to Console and must name `opencode/minimax-m3` and set `provider_budget_confirmed: true`. The trial generator defaults to fixture without a model argument. An explicit adapter and custom command cannot be combined. Optional `worker_command` remains a trusted absolute argv override for independent adapters. The built-in worker uses `integrations/opencode-v2/node_modules/.bin/bun` and `integrations/opencode-v2/src/worker.mjs`. Older initialized states are not migrated in place; read-only status and recovery remain available. Its JSON stdin is `{role,prompt,model,projectDir,output_token_allowance,coordination,bridge_timeout_ms}` (the final field is host-owned); JSON stdout is `{edits:[{path,content}],summary,usage:{input_tokens,output_tokens,cost_usd}}`. The bridge runs outside the sandbox because it needs provider credentials; model tools must be disabled by that bridge. Provider projectDir is a new empty directory separate from copied source, preventing source `.opencode` configuration from becoming host plugin authority.

During the default OpenCode bridge attempt, the host writes `state/gateway-phases.json`
with only allowlisted phase names (`request`, `server`, `valera`, `specialist`,
`usage`, `cleanup`), state (`start`, `ok`, `error`), integer elapsed milliseconds and final
process outcome (`OK`, `ERROR`, `TIMEOUT`). No raw stderr, prompts, model text,
credentials or stack traces are persisted. This advisory log is not proof of
provider delivery, authorization, spending or completion. On timeout, the last
`start` phase can identify where progress stopped, but not whether the upstream
provider executed or billed the request. If saving diagnostics fails, this
must never permit retransmission. Injected fixture workers do not produce this log.
The two model prompts now share a host-supplied bridge deadline with a
4-second local finalization reserve. The SDK interruption is limited to one second and closing the SDK to two seconds; phase logging includes cleanup. The host's 80-second
subprocess cap remains intact because the existing lease lasts at most
90 seconds. An expired stage still means UNKNOWN provider outcome, never an
automatic retry. Reasoning/cache token counts default to zero only when
absent; missing required tokens fail closed. A missing or nonfinite SDK cost
remains null and HOLD. SDK cost=0 is an explicit report, not independently
verified provider billing or an authoritative zero-price tariff.

`init` requires a clean source repository matching the exact SHA. It copies committed regular files from raw `git ls-tree`/`git cat-file` blobs, excluding Git metadata and rejecting special files, secret paths, files over 1 MiB and repositories over 32 MiB. Committed `.gitattributes` export/clean transforms cannot hide tests or alter these raw inputs. Target commits use the exact raw tested blobs and executable bits. The source repository is never modified. State and output are new separate canonical nonsymlink directories outside the source repository; parent traversal is rejected before creating state. Trial scope is a nonempty list of exact existing tracked file paths. A conservative filename rule rejects obvious authentication, payment, policy, deployment and other high-risk changes. This is a bounded LOW-risk trial policy, not a general risk classifier: operators must not submit changes whose actual risk exceeds LOW. Tests are supplied by the operator as the acceptance contract; the runtime does not infer business correctness from arbitrary passing tests.

`run` holds an exclusive host lock and executes one attempt. Jev preflight is durable and advisory before planning; missing Jev transport is recorded as unavailable. The host reserves the explicit finite dispatch token/cost reservation (not a proven provider-wide spend bound), claims one outbox effect, obtains scoped grants and leases, and requests inert edit proposals. The actual context compiler loads and hashes mandatory role/policy instructions; the actual scheduler checks the singleton task is ready before assignment. Mandatory instructions and scoped source are JSON delimited; common secrets are redacted. The compiler receives an explicit host UTF-8 byte counter for this trial, providing a conservative input ceiling rather than an exact tokenizer count. Its token-named counters must therefore be interpreted as byte ceilings in this profile. The output allowance is capped at 4096 and sent to the pinned bridge for provider output enforcement. Actual usage is reconciled; any usage above the reserved dispatch allowance returns HOLD before edits, with the actual overrun retained in the budget ledger.

Provider actual input/output tokens and finite actual cost are required before edits. Unknown actual cost places the run on HOLD with reservation retained. No unknown cost is substituted with zero. System One advice does not expose actual token/cost usage through this transport: configured live Jev calls are not reconciled into the worker budget. A provider-wide hard spend cap and an agreed Jev price/accounting mechanism remain a prerequisite for cost-constrained live trials; no total-cost enforcement is claimed. An absent Jev provider makes no network call and incurs no asserted charge. Failed/crashed/ambiguous provider calls become UNKNOWN and are never retransmitted by run or recover. One run does not retry or resume; a reconciled new task requires explicit host action.

The host applies at most 1 MiB of scoped edits through directory file descriptors with no-follow checks and denies symlinks, hardlinks, scope escapes and duplicate edit paths. It publishes immutable bytes while the original lease is valid, revokes the edit grant and releases that lease, and creates a real Git commit in a separate host-only checkout initialized from the pinned base, and pins that actual commit SHA. Git metadata never enters the worker mount. A fresh revision-bound lease and read/test grant precede the test subprocess. The configured test argv executes only through `run_private`; no host fallback exists. Source mutations by tests invalidate evidence. All subprocesses are synchronously joined before cleanup.

Exact-target host attestations cover `relevant_checks`, deterministic `basic_review` of the changed-file scope, and the configured acceptance-test mapping. `verify_bundle` validates these receipts before completion audit. LOW-risk deterministic review is not independent specialist QA. Completion Jev is explicitly disabled in the default 3.0 trial profile and recorded as policy-skipped. With a separately reviewed custom worker profile, configure `jev_provider` (`opencode` or `typesafe`) and `jev_model` to activate System One using host `OPENCODE_API_KEY` or `TYPESAFE_API_KEY`. Missing credentials yield durable unavailable advice; required completion then yields HOLD. Grants are revoked, leases released and unresolved effects checked before DONE. On HOLD, exception cleanup revokes the local grant and conservatively fences all active task leases as SUSPECT; it never asserts reconciliation based on an exception. The new output directory contains `result.json`, immutable artifact bytes, evidence and test outputs; state retains immutable publications, actual test logs, evidence records, SQLite events and a redacted run trace. The output uses publication references rather than silently editing the original repository.

`recover` atomically marks interrupted DISPATCHING effects and in-flight Jev attempts UNKNOWN and every surviving task lease SUSPECT from SQLite, even if the run.json pointer was lost, reports HOLD, and never executes provider/shell/Git effects. A trusted operator must confirm external outcomes and fence workers before reissuing any work. `halo` exports one redacted actual trace and returns HOLD because that trace cannot constitute distinct training, validation and holdout datasets. It creates no synthetic optimization data. To evaluate existing actual datasets, supply all three `--train FILE --eval FILE --holdout FILE` JSON arrays of redacted trace records. The trusted evaluator verifies disjoint memberships and binds the durable attempt ledger, actual target commit and policy. Results are offline proposals only and never change runtime policy.

Verification: `python -m unittest discover -s tests/runtime -v`. Runtime tests inject a fixture worker and sandbox callbacks explicitly; they prove lifecycle wiring, not live model execution or Linux isolation. Production CLI never exposes those callback seams. Real provider smoke and actual sandbox activation evidence must be collected separately on the trial host.

The parser accepts historical OMO phase records solely for read-only diagnostics.
Native v2 profiles do not admit additional live Jev calls because their cost is
not reconciled into the worker reservation. Existing advisory Jev/HALO contracts
remain; synthetic v2 runs are not admitted as actual HALO inference evidence.
