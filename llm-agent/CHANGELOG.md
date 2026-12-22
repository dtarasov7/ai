# Changelog

Changes are recorded by released version. The agent version is defined by `APP_VERSION` in `coding_agent.py`.

## [1.8.25] - 2026-12-20

- Keep working in all phases after a series of calls without confirmed progress and remind the model to assess the results. Decode valid JSON arrays supplied as strings before validating tool arguments.

## [1.8.24] - 2026-12-20

- Skip duplicate calls at the threshold and tell the model the attempt number so it can recover. Review no longer stops after 16 calls without edits.

## [1.8.23] - 2026-12-20

- Let review request fresh source within text and context limits. Include small files in full and reuse previously supplied ranges.
- Estimate prompt growth from observed token density and log the calculation that triggers automatic compaction.

## [1.8.22.post2] - 2026-12-20

- Show shell command outcomes in Timeline and omit the duplicate status lines from Chat.

## [1.8.22.post1] - 2026-12-20

- Use lowercase configuration keys in YAML and JSON.

## [1.8.22] - 2026-12-20

- Delegate generation limits to the backend when a profile omits max_tokens or reasoning_budget_tokens or sets them to auto. Strata deep uses server defaults. Set context_window and compact_threshold_percent to control context compaction independently.

## [1.8.21.post1] - 2026-12-20

- Show up to 240 characters of the user request in abtop-py by default. Metadata mode omits user messages.

## [1.8.21] - 2026-12-20

- Add tool_mode with builtin, hybrid and shell (default). Shell uses the strict sandbox for project commands and disposable review tests. Changes are transferred one file at a time.

## [1.8.20] - 2026-12-20

- Make strict-mode CPU quotas configurable through sandbox_require_cpu_quota. The default is off. Strict mode retains memory, process and wall-clock limits.

## [1.8.19] - 2026-12-20

- Enrich abtop-py monitoring with relative tool paths, check targets and outcomes, plan progress and stop codes. Add optional full detail for conversation, shell commands and search patterns.
- Report actual sandbox availability at startup and in /tools. Default the sandbox to strict in JSON and YAML, with the --sandbox flag taking precedence.

## [1.8.18] - 2026-12-20

- Add run_command with isolated Bash, bounded output and optional transfer of a single UTF-8 file. Require a successful strict sandbox probe. Enable the private monitoring journal in shipped configurations and add --monitor-log and --no-monitor-log overrides.

## [1.8.17] - 2026-12-20

- Add opt-in abtop-py session logs with activity, tool timings and model usage. Add Direct, Standard and Complex workflow selection. Prefer complete new files and recover eligible truncated creation drafts without publishing partial files.

## [1.8.16] - 2026-12-17

- Keep validation and review scope when a user resumes unfinished work. Keep denied early closure separate from implementation defects, and require blocking findings to be resolved before closing a plan.
- Route clear read-only requests away from writes. Review startup and first execution for new executable deliverables on either route. Keep relevant static warnings and require a cause and behavior change when accepting a direct repair.
- Share the review inspection budget. Bound repeated direct edits and require a concrete defect for each follow-up edit. Reuse an accepted direct completion report and advance explicitly marked automatic-check steps when checks are accounted for.

## [1.8.15] - 2026-12-17

- Start recognizable defect reports on the direct route. Promote to planning for observed implementation dependencies or a new project. Reuse discovery when preparing the plan.
- Record per-instruction file baselines alongside session backups. Use the current change set for validation and final review. Allow evidence-based closure of redundant plan steps after review and preserve the retired steps in `/acceptance`.
- Use risk-based step review and one focused causal review for direct repairs. Reuse existing validation results. Trace initialization, first use and loop progress for new executable deliverables. Limit additional evidence to unresolved acceptance questions.
- Check HTML counter fixture applicability before offering or running its adapter. Ship `coding_agent.json` for standard-library startup. Use `--config coding_agent.json` explicitly to select it. YAML configuration remains available with PyYAML. Runtime and isolation tools are optional and unavailable checks are reported.

## [1.8.14] - 2026-12-17

- Accept empty optional evidence arrays and restore the equivalent pending call from 1.8.13. Carry verified conclusions and unresolved questions forward when fetching evidence.
- Review small repairs against the prior verdict and the repair diff. Allow a single source-based reconsideration for a disputed blocker. Separate recommendations from blocking findings and allow related blockers with individual verification criteria.
- Apply disjoint replacements in one file through `edit_file_batch` as one atomic edit with one revision and the usual syntax check.
- Use shorter generation for argument repair, review continuation, focused repair review and final reports. Record review modes separately in `/acceptance`.

## [1.8.13] - 2026-12-17

- Distinguish accepted reviews, confirmed defects and missing evidence. The controller reads the requested source ranges within a bounded budget. A correction step uses verification tied to its reported defect.
- Reduce long working histories to recent exchanges, relevant current source and unresolved diagnostics. Add a definition outline to review requests. Keep separate budgets for short reports and analysis.
- Permit additional automatic compactions after implementation progress and persist the reason and budget details when execution reaches a limit. Report request counts, tokens and latency by step and phase in `/acceptance`.
- Describe the scope of registered checks when planning and reject unavailable checks or plans that use the counter adapter outside its supported scenario.

## [1.8.12] - 2026-12-16

- Focus step reviews on the active acceptance criterion and group planned placeholders. Keep all requirements in the final integration review.
- Discard a token-truncated review and automatically request one concise `submit_review` verdict within the run budget. Strata phase profiles disable thinking for that retry unless the user explicitly overrides thinking or reasoning.
- Resume pending 1.8.11 reviews after `length` with the compact prompt on `/continue`. A second truncation preserves the task without accepting the review or editing source.

## [1.8.11] - 2026-12-16

- Require source inspection independently of syntax and other automated checks. Preserve the obligation to inspect unseen deletions across edits.
- Review saved code changes at each implementation step and review the integrated result before reporting completion, including direct code changes. Each review uses a separate model request with the task, acceptance criteria and saved source or diff. Keep interface contracts, units and pending obligations across steps and compaction.
- Require a concrete boundary check. Prompt reviewers to compare numerical results at different time steps. Flag possible duplicate functions and empty stubs in Python and JavaScript, including inline scripts, and point to uses of JavaScript rates documented per second.
- Reopen rejected work and allow three correction cycles per step and for integration. Persist review state across resume, invalidate stale evidence and show integration review freshness in `/acceptance`. Source review does not establish runtime correctness.

## [1.8.10] - 2026-12-16

- Preview the latest saved edit and keep observations of unchanged lines across subsequent edits. Fetch missing pages within a bounded preview and keep the active step diff available on request.
- Automatically check Python, JavaScript, supported inline scripts and Bash syntax after saving when the isolated checker is available. Include the result in the write response.
- Link checks to the active requirement automatically, support selecting other requirements by step number, and accept completion of the active step without an explicit ID.
- Keep saved step reports intact and shorten them in the model's working context.

## [1.8.9] - 2026-12-16

- Reserve the final review correction budget for final review. Hide edits when that budget is exhausted.
- Fetch one continuation page of an incomplete saved diff automatically and include it before the next model response.
- In Strata, keep common inspection tool schemas first and preserve the conversation prefix in workflow recovery when it fits the context budget.

## [1.8.8] - 2026-12-15

- In adaptive planning mode, the controller selects a workflow from the model's assessment of requested outcomes and dependencies.
- Switch adaptive direct work to planning after the first token limit hit without a tool call during implementation, or when a write targets a second file. Keep existing edits.
- Start plans that build a new file in multiple steps with a runnable skeleton and add each planned component in its own step.

## [1.8.7] - 2026-12-15

- Keep adaptive research focused on workflow selection. Retry a truncated survey with a single tool, then switch to planning if it is truncated again.

## [1.8.6] - 2026-12-15

- Rename the llama.cpp backend to `llama`.

## [1.8.5] - 2026-12-15

- Keep the full analysis budget in adaptive mode and allow one larger retry for truncated responses without write tools.

## [1.8.4] - 2026-12-15

- Remove the unused default-model setting. Unknown top-level YAML keys produce a warning and are ignored.

## [1.8.3] - 2026-12-15

- Add live reasoning display modes, an independent `r` hotkey and opt-in per-request text recording.
- Record metrics for reasoning fields supplied by the backend, including partial streams.

## [1.8.2] - 2026-12-14

- Recover from interrupted generation and context compaction within a bounded request budget.
- Use the response token budget and keep independent transport and file safety limits.
- Preserve observations of unchanged lines and credit verified inline JavaScript ranges when completing a stage.

## [1.8.1] - 2026-12-14

- Add opt-in artifact policy enforcement over the prepared `/apply` file set. Each mandatory rule declares file scopes, treatment of existing findings and an optional draft gate.
- Distinguish mandatory rule matches, incomplete coverage, analyzer failures and publication conflicts. Bound retries of rejected draft payloads across resume.
- Add scoped analysis for Ansible TLS validation options, Bash `eval` with variable expansion and direct JavaScript HTML sinks, including inline HTML scripts.

## [1.8.0] - 2026-12-14

- Add local Kubernetes and Python security guidance in trusted `off` and `warn` modes. Compare complete file candidates through a bounded parser and return new or stronger findings with the saved diff.
- Retain instruction baselines and warning deduplication through resume. Add `/security-review` and a private metadata-only warning journal.

## [1.7.1] - 2026-12-14

- Add `/acceptance` with requirement IDs, check scopes, input fingerprints from the executed snapshot, freshness, limitations and publication status.
- Add isolated Node.js checks for JavaScript and supported inline HTML syntax and for a fixed HTML counter behavior scenario with a simulated DOM and clock.

## [1.7.0] - 2026-12-14

- Add opt-in adaptive planning. A bounded read-only survey chooses an explanation, a focused single-file edit, or a plan for dependent work. A focused task can move to planning and keep its saved edits.
- Count fresh inspection evidence as progress. Bound final-review repairs and retain routing and budgets across resume. Use domain-neutral planning and verification instructions.

## [1.6.1] - 2026-12-14

- Add opt-in `--inference-mode adaptive`. Account for tool schemas, the response reserve and a chat-template margin, preserve explicit output limits, and check whether compaction can fit before sending it.
- Use a shorter reserve for turns without new source writes and a stable tool schema order. Record the generation options sent over HTTP alongside request timing.

## [1.6.0] - 2026-12-14

- Add opt-in `pruned` and `focused` history selection. `legacy` remains the default. Record the selected mode in the response journal.
- Preserve exact user requests and recent complete tool exchanges through `/compact`, archive the pre-compaction transcript, and allow reads to retrieve unchanged source again when its text has left the request.

## [1.5.2] - 2026-12-14

- Run an unambiguous required check automatically before completion. Preserve tool budgets, persisted evidence, failure diagnostics and sandbox-blocking behavior.

## [1.5.1] - 2026-12-13

- Return a bounded diff after saving a write. Count the transmitted part toward plan review and provide changed ranges and a continuation offset for partial previews.

## [1.5.0] - 2026-12-13

- Share a per-request tool and validation contract between prompt construction and response validation. Move dispatch limits, inspection accounting and incomplete-response recovery out of the main loop.

## [1.4.14] - 2026-12-13

- Discover existing Python tests in the root and under tests/, support pytest conventions and explicit runner targets, and distinguish empty collection, unavailable runners and execution failures.

## [1.4.13] - 2026-12-13

- Require current observations of all changed areas in a plan step. Track paged diffs for deleted lines and distinguish successful scoped checks from source review.

## [1.4.12] - 2026-12-13

- Correlate model requests, tool results and controller rejections by user instruction and request ID. Record durations, retries, token usage and reported cache counts in the existing journals.

## [1.4.11] - 2026-12-13

- Highlight submitted user tasks in the terminal for both direct input and the task editor.

## [1.4.10] - 2026-12-13

- Highlight plans, phases, request steps, step splits and results in interactive terminal output.

## [1.4.9] - 2026-12-13

- Tell the model which tools remain after its source inspection budget is reached. Start recovery after the first invalid call at that boundary and persist one attempt per step and revision.

## [1.4.8] - 2026-12-13

- Aggregate empty stream deltas in each response journal. Prompt the model after saved edits and premature completion calls to inspect the saved revision before completing a planned step.

## [1.4.7] - 2026-12-13

- Write Unicode text directly as UTF-8 in response.json summaries.

## [1.4.6] - 2026-12-13

- Add explicit planning and direct-edit prefixes, approval before execution, revision of unfinished plan steps, and a Russian plan language setting.

## [1.4.5] - 2026-12-13

- Explain plan dependency order and how to put several acceptance conditions in the same step entry before the model calls `set_plan`. Invalid calls report the counts or the position of the empty entry.

## [1.4.4] - 2026-12-13

- Raise the per-step description limit from 500 to 800 characters for plan creation and step splitting.

## [1.4.3] - 2026-12-13

- Keep separate prompt calibration for main and short recovery requests. Require an explicit user request for plan reordering and an active step ID for completion.

## [1.4.2] - 2026-12-13

- Remove an empty `old_text_note` from edits before validation. Ask for a fresh call when argument repair cannot succeed. Older sessions with no permitted corrections can continue.

## [1.4.1] - 2026-12-13

- Direct edits allow two post-edit inspections per saved revision. The budget survives session restoration and continuation.
- After those inspections the controller exposes the exact missing check or requests a final answer with the recorded validation limitations. A failed check can still trigger a focused repair.
- Direct write results now describe the next actions for the direct workflow.

## [1.4.0] - 2026-12-13

- Focused requests use a direct inspect, edit and validate loop. Larger tasks retain planned stages and separate analysis and execution settings.
- Explicit follow-ups that reorder an existing plan apply the priority first. Ordinary stage completion uses the observed revision and available checks. Separate source review is optional via `complete_step(review=true)`.
- Two consecutive workflow rejections trigger one focused diagnostic turn with the available actions and recent evidence.
- The startup log, response metadata and tool journal identify the agent version.

## [1.3.0] - 2026-10-13

- External coding_agent.yaml configuration with --config, strict validation and preserved defaults; added PyYAML dependency and YAML examples.
- Strata balanced uses medium effort with a 2048-token reasoning budget; deep uses high effort with no separate budget. Both retain max_tokens=8192.
- Updated Strata fast/deep sampling to Qwen3.8-Flash-Next recommendations; added validated min_p, presence_penalty and repetition_penalty profile fields. The complete-response limit remains 8192.


## [1.2.0] - 2026-10-07

### Added

- Ollama backend and fast/deep profiles with an 8192-token limit; thinking maps to reasoning_effort and unsupported extensions are rejected.

- Profile sampling settings: Strata deep uses temperature=0.6, top_p=0.95 and top_k=20; values are validated and switching to fast removes them.

## [1.1.0] - 2026-10-07

### Added

- llm_profiles replaces global model aliases with backend-scoped model/thinking/reasoning settings and max_tokens=8192. Strata defaults to fast; deep uses low with budget 512. Applying profiles replaces parameters, marks manual overrides and rejects unsupported settings.

- Verified live Strata compatibility (qwen3.8-flash-next-iq3_xxs, context 131072); documented reasoning switches, effort levels, separate budgets and the off override.

- Configurable 500/500 step budgets via --max-steps, --continue-steps and matching session commands; Russian keyboard-layout command correction including argument correction.

- Terminal highlighting for important stops and errors; the step-limit notice explains the LLM request budget and continuation through /continue.

- Separate reasoning, text and tool-argument character counts, with started tool names during generation and on exit, without exposing contents.

- SSE streaming with progress, a 8192-token response budget, `--max-tokens`, `/max-tokens` and `--no-stream`. Truncated responses stop without tool execution or automatic retry; large tasks proceed incrementally.

- Report loaded `AGENTS.md`, display instruction information in `/context`, and add `/compact` to summarize the current task while retaining instructions, skills, state and a conversation archive.

- Project-local skills in `.agents/skills/<name>/SKILL.md`: `/skills [NAME]`, TAB completion, brief task catalogs, explicit `$name` loading and model tools `list_skills`/`read_skill`; loaded instructions survive task resume.
- Brief LLM request summaries, response elapsed times and `--llm-timeout` for configurable chat waiting.
- `/edit` terminal task editor with multiline clipboard paste, cursor editing, Alt+Enter submission, double-Esc cancellation and persistent draft history navigated by Ctrl+P/Ctrl+N; cancelled text is retained.
- Default `--sandbox portable` runs bubblewrap checks without a user systemd manager or cgroup delegation; `--sandbox strict` retains verified aggregate cgroup limits.
- `/security` reports selected mode, active limits and the reduced resource guarantees of portable mode.

### Fixed

- Added a dedicated Strata backend type: context capacity uses meta.n_ctx rather than vLLM max_model_len. Verified JSON/SSE, tool fragments, final usage and disabling reasoning.

- Subsequent messages and /edit continue the current conversation with prior answers and tool results; /new explicitly clears context. Follow-ups retain file state and support explicit skill loading.

- Malformed tool argument JSON now reports the tool, size and error position without contents, rejects the whole batch and persists repair instructions for /continue. Rejected responses display token usage and finish_reason.

- Give non-streaming chat responses a default 600-second socket timeout instead of the shared 120 seconds; report timeout duration and recovery steps explicitly.
- Recognize alternate Home/End terminal sequences in `/edit`; place its line-bordered modal in the bottom half of the screen with title/hints on the borders, and print the submitted task before LLM execution.
- Make `/diff` show only current-task edits, so files created earlier in the session are not shown as wholly new; use `/diff --session [PATH]` for the original session-wide view.
- Keep pasted multiline tasks together with GNU Readline bracketed paste and preserve them as one history entry.
- Translate `/help`, `/help tools` and `/tools` output into Russian while keeping command and tool identifiers unchanged.
- Show only pending file names and added/removed line counts before `/apply` confirmation; keep full diffs available through explicit `/diff`.
- Reconnect the latest compatible session with unapplied changes on restart, so `/apply` no longer sees a new empty copy; add `--new-session` to request a fresh copy.
- Replace the automatic full task diff with per-file added/removed line counts; `/diff [PATH]` now shows one selected file, including paths copied from the final output.
- Remove unsupported bubblewrap `--size` arguments, allowing live checks on bubblewrap 0.6.3; private `/tmp` has no separate hard quota.
- Show absolute agent-copy file paths and `/diff` → `/apply` guidance after completion, blocking, errors, cancellation and iteration limits.
- Clarify staging versus original publication at startup and in model instructions; discourage unchanged retries after sandbox infrastructure failures.

## [1.0.0] - 2026-10-05

### Added

- Single-file Python 3.8+ CLI agent using only the standard library.
- OpenAI-compatible llama.cpp/vLLM adapters, model discovery, fast/deep profiles and optional thinking parameters.
- UTF-8 file tools, bounded listing/search, exact unique edits, atomic publication and original-content backups.
- Isolated session copies, read-only originals, conflict-checked `/apply`, initial-baseline `/revert`, `/discard` and explicit `/resume`.
- Mandatory disposable bubblewrap checks with network isolation, fake HOME, private temporary storage, clean environment, no_new_privs and kernel-verified cgroup/resource limits.
- Python compilation, unittest and pytest checks; Bash syntax/ShellCheck and controlled offline Ansible syntax/lint checks with temporary role wrappers.
- Explicit check statuses, per-file diagnostics, resource/timeout reporting and quarantine when descendant termination cannot be verified.
- AUTO/REVIEW editing, bounded model/tool loops, repetition protection and task persistence.
- Readline editing, per-project history, TAB completion and detailed tool/check progress.
- Per-response and cumulative token statistics, context metadata discovery and explicit rough occupancy estimates.
- Built-in offline self-tests and guarded integration tests.
- English/Russian source documentation, README, user guides and six translated architecture diagrams.
- Version 1.0.0 in the startup banner and the `--version` command.

### Validation limitations

- Live sandbox integrations were skipped in the verification environment because the user service lacks the required `cpu.max` controller; `ansible-lint` is also absent.
- Static syntax/lint checks do not establish script runtime correctness, Ansible converge or idempotence.
- Snapshot growth is monitored rather than enforced by a hard filesystem quota; same-UID hostile host races are outside the file-jail threat model.
