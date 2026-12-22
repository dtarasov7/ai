# Coding Agent — User Guide

Use `@direct`, `@standard`, or `@complex` before the task. Direct handles a focused change or a single-file deliverable. Standard groups related changes into a short plan. Complex keeps intermediate reviews for source changes. The selected workflow and its reason persist with the task.

The shipped configurations enable the abtop-py journal. Use `--monitor-log` or `--no-monitor-log` to override the configuration for one process. The agent writes private JSONL files under `sessions/` in its state directory. The journal includes activity, tool names and token usage where the backend reports it.

The default `monitor_detail: preview` records up to 240 characters from the start of each user request. Select `metadata` to omit the user text. Both modes record relative tool paths, check targets and outcomes, plan progress and stop codes. Use `--monitor-detail full` or `monitor_detail: full` to also record the task text beyond the preview, assistant messages, shell commands and search patterns. Logged text can contain sensitive data. The structured export excludes file contents, patch bodies, raw tool output and model reasoning fields.

Startup and `/tools` report whether the sandbox enables `run_command` and why it may be unavailable. A successful strict-mode probe enables `run_command` during implementation. Bash runs with the copied project as its working directory. Use `/tmp` for temporary scripts. The agent discards snapshot edits unless the call specifies one file in `path`. Successful transfer goes to the agent copy. Keep formal checks in `run_check`.

This guide describes the behavior implemented in `coding_agent.py`. [Русская версия](UserGuide-ru.md) has the same section structure and examples. For a short introduction, see [README.md](README.md).

Reasoning and response limits are configured separately for analysis and execution; see Reasoning by phase.

### Ollama

Run `python coding_agent.py --workspace /path/to/project --backend ollama --model YOUR_MODEL`. The default address is http://127.0.0.1:11434; change backends in coding_agent.yaml for a remote server. Use an installed model supporting tool calls. /model lists available IDs.

Reasoning and response limits are configured separately for analysis and execution; see Reasoning by phase.

Set --context-window N for active-context statistics: the adapter does not assume training capacity is Ollama runtime context. This option does not configure the server. API reference: [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility).

## 1. Purpose and operating model

Coding Agent is a terminal agent for code creation, focused changes, traceback investigation, refactoring and test updates. You enter a task in natural language; a local LLM requests a small set of validated tools. The agent applies edits and returns actual tool results to the model.

Three locations have different roles:

| Location | Role |
| --- | --- |
| Original project | Source selected by `--workspace`; model tools cannot write to it. |
| Agent workspace | Independent session copy where edits accumulate. |
| Check snapshot | Fresh disposable copy used by a sandboxed checker; changes are never copied back. |

A completed task means the agent has finished its bounded workflow. It does not mean that edits have been published: `/apply` is a separate user action. Static check success proves only the corresponding syntax/lint result.

## 2. Requirements and preflight

The agent needs Python 3.8+ and PyYAML: `python -m pip install -r requirements.txt`. Secure project checks require Linux, an unprivileged OS account, trusted root-owned `bwrap` and usable unprivileged namespaces. Portable mode needs no user systemd manager or delegated cgroup controllers. Strict mode is the default and requires trusted `systemd-run`/`systemctl`, a reachable user manager, cgroups v2 and usable memory and PID controllers. The executing Python must resolve to a trusted system installation under `/usr`; a runtime in a user HOME is rejected for secure checks.

The backend must expose model discovery and OpenAI-compatible chat completion with structured tool calls. Configure the server separately. The agent does not install packages or configure system delegation.

Optional tools must already be available in trusted system locations. This includes Bash, ShellCheck, Ansible tools and Node.js. A project virtual environment is excluded from snapshots by default and is not mounted into checks. Pytest must be importable by the system Python used inside the sandbox.

After startup, run `/security`. `ENABLED` requires a successful real probe; `DEGRADED` means secure validation is unavailable. File editing can still operate in the isolated session, but a `SANDBOX_ERROR` prevents the agent from claiming validated completion. The startup probe does not require an LLM request.

## 3. Launching and command-line options

Run the script from a shell:

```bash
python3.8 coding_agent.py --version
python3.8 coding_agent.py --help
python3.8 coding_agent.py --workspace /home/user/projects/demo --backend llama --model qwen36-fast
python3.8 coding_agent.py --workspace /home/user/projects/demo --sandbox strict  # explicit strict mode
```

The normal banner prints the running version, original and copy paths, `NEW` or `RESUMED` session status, backend, model, editing and sandbox modes, step limit, state path and security status. Startup reconnects the latest compatible saved session with unapplied changes or creates a new copy. A resumed session restores the task and saved model. `/apply` can then check and publish its files after confirmation. Use `/resume` to reconnect a task manually when it has no pending file changes.

| Option | Meaning and default |
| --- | --- |
| `--workspace PATH` | Original project directory; default is the current directory. |
| `--config PATH` | Complete YAML settings file; defaults to coding_agent.yaml beside the script. |
| `--backend NAME` | A key in backends: llama, vllm, strata, ollama. default_backend sets the local default. |
| `--model NAME` | Explicit server model ID; overrides the backend's configured model. |
| `--context-window TOKENS` | Positive token capacity override for statistics and the context guard. |
| `--context-mode MODE` | Select `legacy`, `pruned` or `focused`. Overrides YAML `context_mode`, which defaults to `legacy`. |
| `--inference-mode MODE` | Select the request budget policy. `legacy` is the default. `adaptive` calculates a separate prompt allowance. |
| `--planning-mode MODE` | Select `legacy` (default) or opt into adaptive workflow selection for automatic requests. |
| `--llm-timeout SECONDS` | Positive chat HTTP socket timeout; default 600 seconds. |
| `--max-tokens N` | Per-response token limit, default 8192; sent as max_tokens. |
| `--no-stream` | Non-streaming mode for incompatible servers. |
| `--review` | Start in REVIEW instead of AUTO. |
| `--new-session` | Force a fresh isolated copy even if an earlier session has unapplied changes. |
| `--sandbox portable\|strict` | Override the `sandbox` setting in YAML or JSON. Default `strict` requires a user systemd service and verified cgroup limits. |
| `--state-dir PATH` | Private state path; default described in section 16. |
| `--self-test` | Run built-in tests without an LLM server and exit. |
| `--version` | Print the script name and version, then exit. |
| `--help` | Print argparse help and exit. |

State and original project paths must be disjoint: neither may contain the other. For example, use `/home/user/projects/demo` with `/home/user/.local/state/coding-agent`, not `demo/.agent-state`. The initial copy rejects unsafe links/special files and has configured size/entry limits.

## 4. Backend configuration

Settings are loaded beside the script regardless of the working directory. Example: `python coding_agent.py --config /path/to/settings.yaml --max-steps 100`. CLI options take precedence; YAML changes require a restart. Copy the complete coding_agent.yaml for an alternative file: unknown top-level keys are ignored with a startup warning. Duplicate keys, missing required settings and invalid values for recognized settings cause an error. backends contains servers and credentials, llm_profiles defines profiles, llm_parameters contains baseline generation parameters; remaining fields control limits, timeouts and checks. Quote thinking values `"on"` and `"off"`. Allowed tools, the system prompt and mandatory check isolation remain defined in code. Startup shows the configuration path.

Edit [coding_agent.yaml](coding_agent.yaml) beside the script or select a complete alternative file with `--config PATH`. Replace shipped LAN addresses with reachable URLs. URLs may include `/v1` or the server root; the chat adapter supplies the missing prefix. Embedded URL credentials, query strings, fragments and redirects are rejected.

```yaml
# File excerpt; keep the remaining fields from coding_agent.yaml.
backends:
  llama:
    type: llama.cpp
    url: http://127.0.0.1:12345
    api_key: null
    model: null
    context_windows:
      your-fast-model-id: 32768
  vllm:
    type: vllm
    url: http://127.0.0.1:8000/v1
    api_key_env: VLLM_API_KEY
    model: null
  strata:
    type: strata
    url: http://127.0.0.1:8080
    api_key_env: STRATA_API_KEY
    model: null
  ollama:
    type: ollama
    url: http://127.0.0.1:11434
    api_key: null
    model: null
llm_profiles:
  strata:
    fast:
      model: null
      analysis:
        thinking: 'on'
        reasoning_effort: medium
        reasoning_budget_tokens: 2048
        max_tokens: 8192
        temperature: 1.0
        top_p: 0.95
        top_k: 20
        min_p: 0.0
        presence_penalty: 0.0
        repetition_penalty: 1.0
      execution:
        thinking: 'off'
        max_tokens: 8192
        temperature: 0.7
        top_p: 0.8
        top_k: 20
        min_p: 0.0
        presence_penalty: 1.5
        repetition_penalty: 1.0
        reasoning_effort: none
        reasoning_budget_tokens: 0
    balanced:
      model: null
      analysis:
        thinking: 'on'
        reasoning_effort: high
        reasoning_budget_tokens: 0
        max_tokens: 8192
        temperature: 1.0
        top_p: 0.95
        top_k: 20
        min_p: 0.0
        presence_penalty: 0.0
        repetition_penalty: 1.0
      execution:
        thinking: 'off'
        max_tokens: 8192
        temperature: 0.7
        top_p: 0.8
        top_k: 20
        min_p: 0.0
        presence_penalty: 1.5
        repetition_penalty: 1.0
    deep:
      model: null
      analysis:
        thinking: 'on'
        reasoning_effort: high
        reasoning_budget_tokens: 0
        max_tokens: 8192
        temperature: 1.0
        top_p: 0.95
        top_k: 20
        min_p: 0.0
        presence_penalty: 0.0
        repetition_penalty: 1.0
      execution:
        thinking: 'on'
        reasoning_effort: high
        reasoning_budget_tokens: 0
        max_tokens: 8192
        temperature: 1.0
        top_p: 0.95
        top_k: 20
        min_p: 0.0
        presence_penalty: 0.0
        repetition_penalty: 1.0
```

A configured `api_key` takes precedence over the named environment variable. Prefer `api_key_env` to embedding credentials in the YAML file. The vLLM example reads `VLLM_API_KEY` from the agent environment when constructing its adapter; this API credential is not needed by project checks.

For llama.cpp, use `llama-server` with `--jinja` and a suitable function-calling chat template. Model aliases and router model IDs must match `/model` output. Consult the [official function-calling documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/function-calling.md).

For vLLM, configure `--enable-auto-tool-choice` and a model-compatible `--tool-call-parser`; parser selection depends on the model and server version. Consult [vLLM tool-calling documentation](https://docs.vllm.ai/en/latest/features/tool_calling/). The agent performs its own file/check operations; configuring the model API does not grant server-side access to the project.

### Project skills

Store each skill in `.agents/skills/<name>/SKILL.md` inside the **target project**. Skills are copied into the isolated workspace with the project; edits to the original directory are not synchronized into an already open session. `/skills` lists the current copy's skills and any invalid entries; `/skills name` previews its instructions without launching a task. TAB completes names after `/skills`.

Example `.agents/skills/docstrings/SKILL.md`:

```markdown
---
name: docstrings
description: Add concise function docstrings matching the project style.
---
Read the function implementation before documenting it.
Describe its purpose, parameter types, return value and actual error conditions.
Preserve existing behavior.
```

The directory and `name` must match: 1–64 lowercase letters, digits, hyphens or underscores, starting with a letter or digit. `description` is required. The supported YAML subset accepts plain strings, single/double quoted strings, and `>`/`|` multiline descriptions. Other frontmatter fields are ignored; this is not a general YAML parser. A catalog contains up to 50 directory entries with descriptions shortened to 256 characters. Each skill or resource is limited to 64 KiB and 24000 characters; oversized or malformed instructions are reported rather than silently truncated.

At task start, only skill names, descriptions and paths enter the context. The model can use `list_skills` to refresh this catalog and `read_skill(name)` to load a relevant skill. To explicitly request a known skill, include `$docstrings` in your task, including in `/edit`: `Use $docstrings to document sort_words.py`. Recognized mentions load instructions before the first LLM request (up to eight skills). Unknown dollar-prefixed words remain ordinary task text. Loaded instructions are persisted in the conversation and restored by `/resume`; automatic selection depends on the model.

Referenced text files are read using `read_skill(name, path)`, with `path` relative to that skill directory, for example `references/style.md`. Absolute paths, parent traversal, symlinks and hard-linked files are rejected. Bundled scripts are not executed by skill loading. Skills remain subject to the user's task, existing tool capabilities and sandbox rules. The source directory is project-local; user-wide skill directories are not searched automatically.

### Strata server

Use type `strata` to discover the selected model and alias context capacity from `/v1/models` → `meta.n_ctx`. Type `vllm` supported chat but left the limit unknown because vLLM uses `max_model_len`. Plain responses, SSE, `reasoning_content`, `tools`, fragmented `tool_calls` and final-event usage are covered by tests. The agent executes tools locally; requests do not enable `strata_mcp`.

Example configuration:

```python
"strata": {"type": "strata", "url": "http://127.0.0.1:8080",
           "api_key_env": "STRATA_API_KEY", "model": "strata"},
```

Use the actual model ID from `/model`; the URL may end in `/v1`. `/thinking off` sends `chat_template_kwargs.enable_thinking=false`. Otherwise the server setting applies. `llm_profiles` supplies reasoning_effort and reasoning_budget_tokens per backend profile; verify support in your installed server version. Strata rejects requests when prompt plus output budget exceed context: run `/compact` beforehand or reduce `/max-tokens`.

Sources: [DETAILS.md](https://github.com/Niko1221/Strata/blob/main/docs/DETAILS.md), [serve/server.py](https://github.com/Niko1221/Strata/blob/main/serve/server.py), [serve/frontend.py](https://github.com/Niko1221/Strata/blob/main/serve/frontend.py). Checked main on October 7, 2026; local contract tests do not replace validation against a specific deployment version. A subsequent live probe passed on October 7, 2026: qwen3.8-flash-next-iq3_xxs, n_ctx=131072; streaming answers, a valid tool call without execution and reasoning controls were verified. This adapter does not use Responses API, Anthropic Messages or server-hosted MCP tools.

### Reasoning controls in Strata

Reasoning and response limits are configured separately for analysis and execution; see Reasoning by phase.

Strata defaults to fast. Keep it for routine edits: earlier long reasoning exhausted output budgets. Deep is a starting point for complex analysis, not a measured optimum. Reasoning and the server wrap-up share max_tokens. Without overrides, the server uses high. Live probes confirmed off, low and enforcement of the separate budget.

Select a startup profile with `python3 coding_agent.py --backend strata --profile balanced`. The profile is validated for that backend before creating a workspace. Explicit --model takes precedence over the profile model; --max-tokens N overrides both phase limits. `/profile --current` shows only the active model/profile, modified state and effective analysis/execution parameters, including overrides, without changing settings. `/profile` retains the full output with available profiles; `/profile NAME` applies a profile.

## 5. Models, profiles and thinking

```text
/model
/model your-fast-model-id
/profile fast
/profile deep
/thinking on off
```

`/model` prints the current model, requests available IDs and refreshes model completion suggestions. `/model NAME` selects an ID immediately; availability is determined by the next server request. If no model is configured and exactly one is discoverable, a new task selects it automatically; otherwise choose explicitly. At startup, `--model` takes precedence over the selected profile's `model` and the backend's `model`, in that order.

Reasoning and response limits are configured separately for analysis and execution; see Reasoning by phase.

Reasoning and response limits are configured separately for analysis and execution; see Reasoning by phase.

## 6. Terminal input, history and completion

The first message starts a task. Subsequent messages, including submissions from `/edit`, continue the same conversation with previous answers, instructions and tool results. For example, after an analysis, “save the previous analysis to report.md” includes that previous answer in the model context. Use `/new` to clear the conversation for a separate task. `/continue` proceeds without a new user instruction. A line beginning with `/` is a command. Follow-up messages use the `/continue-steps` budget; the initial task uses `/max-steps`. In an interactive terminal that supports bracketed paste, paste a multiline task and press Enter once after the paste. The pasted newlines remain part of one task; Enter typed outside the paste submits it.

| Key | Behavior in an interactive readline terminal |
| --- | --- |
| Up / Down | Previous / next history entry. |
| Left / Right | Move the cursor within the current line. |
| Home / End | Beginning / end of the line. |
| TAB | Complete the current command or supported argument; show choices when ambiguous. |
| Ctrl+C during input | Cancel the line and return to the prompt. |
| Ctrl+C during a task | Cancel the active iteration; inspect changes before continuing. |
| EOF, usually Ctrl+D | End the input loop. |

History includes entered commands and tasks, including multiline pasted tasks, keeps up to `history_length = 500` entries, and is saved atomically per original project in private state. Consecutive identical entries are not added again. Treat history and saved task messages as local records of your input.

Completion supports slash commands, help topics, modes, profiles, thinking values, known/configured model IDs, directories for `/files` and check names for `/check`. `/model` refreshes server IDs. File-target completion for `/check` is not implemented; enter targets explicitly. Quoted targets with spaces work in `/check`, for example `/check bash_syntax "scripts/backup copy"`. `/files` receives its whole trailing argument directly: use `/files directory with spaces` without shell-style quoting.

When stdin/stdout are not terminals or `readline` is unavailable, plain input remains available, but readline editing, completion and persistent interactive history are not active. Multiline clipboard paste relies on GNU Readline and a terminal that supports bracketed paste.

### Multiline task editor

Run `/edit` to open a terminal modal in the bottom half of the screen. Its line border contains a centered title at the top and keyboard hints at the bottom. This requires an interactive terminal and Python's standard `curses` module. The text is editable before submission; slash-prefixed text inside the editor is task text, not a REPL command. After Alt+Enter, the entire task is printed in the terminal before the LLM starts processing it.

| Key | Editor behavior |
| --- | --- |
| Enter | Insert a newline; keep editing. |
| Left / Right / Up / Down | Move through text and across lines. |
| Home / End | Move to the beginning / end of the current line. |
| Page Up / Page Down | Move ten lines up / down; scroll the viewport. |
| Backspace / Delete | Delete before / after the cursor; join lines at a boundary. |
| TAB | Insert a tab, displayed at four-column tab stops. |
| Terminal paste shortcut (e.g. Ctrl+Shift+V) | Insert clipboard text at the cursor; multiline bracketed paste is inserted literally. |
| Ctrl+P / Ctrl+N | Previous / next editor history entry. Return to the newest position to restore the fresh draft. |
| Alt+Enter | Close and start the entire task; empty text does not run. |
| Esc, then Esc again | Close without running the task. |

Nonempty text is saved on both submission and cancellation. Editor history is separate from command history, keeps up to `history_length = 500` entries per original project, and survives restarts. Consecutive identical texts are not repeated. While browsing history, edits and cursor positions are preserved for the open editor. Cancelled drafts can be recalled through `/edit`, then Ctrl+P. Input cancellation with Ctrl+C also preserves nonempty text.

## 7. Command reference

Exact command names take priority. Other names may use any unique prefix; an ambiguous prefix returns candidate names. For example, `/sec` resolves to `/security`, while both `/mo` and `/mod` are ambiguous between `/model` and `/mode`.

| Command | Behavior |
| --- | --- |
| `/help [tools]` | Print all commands, or model tools; always include allowed checks. |
| `/skills [NAME]` | List project skills or preview one `SKILL.md`; use `$name` in a task to request it. |
| `/edit` | Open the multiline task editor with persistent submitted/cancelled draft history. |
| `/tools` | Shortcut to tool/check help. |
| `/new` | Clear task context while retaining session file changes. |
| `/task` | Show task ID/status, counters, changed paths and recorded check statuses. |
| `/acceptance` | Show requirement links, check scopes, input hashes, freshness and publication status. |
| `/security-review` | Show local security findings and analysis gaps for the current instruction. |
| `/model [NAME]` | List models or select an ID. |
| `/profile [NAME]` | Show profile mapping or select a profile. |
| `/mode [auto\|review]` | Show or set per-edit approval behavior. |
| `/files [PATH]` | List one safe directory in the agent copy. |
| `/changes` | List session changes against the initial baseline. |
| `/diff [--session] [PATH]` | Show current-task changes by default, or all session changes with `--session`; accepts a relative path or an absolute path inside the agent copy. |
| `/revert` | Immediately restore the entire copy to its initial session baseline. |
| `/context` | Show conversation counters and token/context statistics. |
| `/compact` | Summarize the current dialogue, retaining instructions and an archive. |
| `/continue` | Give the current task another bounded iteration budget. |
| `/thinking [auto\|on\|off]` | Show or set the optional template parameter. |
| `/reasoning [auto|manual]` | Automatic phase routing or manual generation parameters. |
| `/plan` | Show plan steps, outcomes and the write size limit. |
| `/execute` | Run an approved plan from `@plan-only` or `@replan`. |
| `/plan-language [auto\|ru]` | Show or set the language for new plan steps and acceptance criteria. |
| `/max-tokens [N]` | Show or change the response limit without restarting. |
| `/resume` | Manually load the most recently persisted compatible task/session; do not run it yet. |
| `/apply` | Summarize pending files and line counts, confirm, back up and publish. |
| `/discard` | Confirm if unapplied changes exist, delete this session copy and exit. |
| `/security` | Refresh isolation probe and display limits, blockers and checker availability. |
| `/check [NAME TARGET ...]` | Run approved semantic validation with optional relative targets. |
| `/quit` | Exit; keep the session copy and persisted state. |

`/task`, `/context`, `/compact` and `/continue` require a current task. `/check` creates a manual-validation task when necessary and defaults to `python_compile`. `/apply` and `/discard` operate on the isolated session independently of a model task. The model cannot invoke these publication commands as tools.

A task run defaults to 500 LLM requests; /continue grants another 500. This step budget is separate from token and context limits. Limit stops and cancellation are highlighted in bold yellow; task errors use bold red. Redirected output, TERM=dumb or the presence of NO_COLOR disable ANSI colors while retaining textual labels.

Set budgets with `--max-steps N` and `--continue-steps N`. Session commands `/max-steps [N]` and `/continue-steps [N]` display or update them. Values must be positive integers. Settings last until exit; the first applies to new tasks and the second to the next follow-up or /continue.

Russian keyboard-layout commands are recognized: `.й` → `/q`, `.рудз` → `/help`, `/вшаа кщдуы.тпштч` → `/diff roles/nginx`. Russian-layout arguments are corrected too: /thinking щаа becomes /thinking off. Already-English arguments remain unchanged, and path letter case is preserved. A dot in place of / is corrected only for existing command names or prefixes; ambiguous prefixes still require clarification.

The conversation remains available after task completion. `/diff` and statistics cover the current conversation until `/new`; follow-ups retain original file versions and check results. Use `/resume` after restarting to recover the conversation. If an older version already replaced the task, `/resume` restores the latest saved task rather than automatically combining earlier conversations.

## 8. Editing, review, publication and rollback

A typical workflow is:

```text
/security
/mode review
Add a --timeout option to backup.py; default 30 seconds; update tests.
/task
/diff
/check python_compile backup.py
/check unittest tests
/apply
```

In AUTO, authorized edits are written to the agent copy immediately. In REVIEW, every proposed creation/edit shows a diff and asks `Apply change? [y/N]`; only `y` accepts it. Rejected edits are returned to the model as an actual rejection. Both modes still require explicit confirmation for `/apply` to the original.

`/apply` compares pending files with the last-applied source hashes. It rejects unsupported deletion, unsafe paths, existing destinations for new files and external source changes. It shows each pending file with added and removed line counts against the **current original**, asks `Confirm action? [y/N]`, checks conflicts again, creates original backups and an intent journal, then publishes each file atomically. It does not print a full diff; use `/diff` explicitly when needed.

Publication is atomic per file, not transactional across the whole project. If publication fails midway, the error lists already-applied paths and the backup directory. Inspect that directory's `apply.json` and backups before choosing recovery; automatic rollback of the original is not provided.

After each task, the terminal lists task file paths and added/removed line counts (`+N -M`) against each file's state before that task. A replacement counts as both removed and added lines. It does not print a full diff automatically. `/diff` compares files with their state before the current task, including files created by an earlier task; `/diff path/to/file.py` filters to one task file. `/diff --session [PATH]` compares with the initial session baseline. The displayed absolute agent-copy path also works as an argument; paths with spaces must be quoted. `/changes` lists session changes, so already-applied edits can still appear there and in `/diff --session`. Repeating `/apply` without new pending changes prints `No unapplied changes.`

`/revert` has no confirmation prompt. It restores the **entire session copy**, including edits from earlier tasks in the same session, to its initial baseline. Already-applied original files remain applied. Consequently, a later `/apply` may propose restoring the original to baseline content; compare the original and agent copy before confirming. `/new` only clears task context and is not rollback.

`/discard` removes the session's project, baseline and manifest after any required pending-change confirmation, then exits. `/quit` leaves the copy available. A discarded session cannot be restored through `/resume`.

## 9. Tools available to the model

| Tool | Inputs and result |
| --- | --- |
| `list_files` | Relative `path`, optional `recursive`; entries and omitted count. |
| `read_file` | Relative file, inclusive 1-based `start_line`/`end_line`; numbered UTF-8 text. |
| `search_text` | Pattern, relative path, filename glob, regex/case flags, result limit; matching paths, lines and text. |
| `create_file` | New relative path and text; refuses an existing file. |
| `edit_file` | Relative path, exact `old_text`, replacement `new_text`; requires exactly one match. |
| `run_check` | Approved name, relative targets, bounded timeout; structured real check result. |
| `get_diff` | Active step diff for one file. Use `path` and `start_char` to select the file and page. |
| `set_plan` | `steps`: create an ordered plan or append steps after completing the previous plan. |
| `split_step` | Refine only the active unfinished step into smaller outcomes. |
| `complete_step` | `result`: finish the current step after observing its result. |
| `list_skills` | No arguments; bounded catalog with names, descriptions, paths and discovery errors. |
| `read_skill` | Required `name`, optional `path` (default `SKILL.md`); read one skill or its local text resource. |

Unknown tools and arguments are rejected. No arbitrary command, executable, shell string, package installation or network tool is exposed to the model. Project `AGENTS.md` is read when starting a task, but it cannot expand these capabilities. The prompt asks the model to inspect relevant files before editing and to keep replacements focused.

Paths must be relative. Absolute/UNC/drive paths, `..`, `.git`, alternate streams, symlinks and reparse points are refused; text reads also reject hard links, binary NUL bytes, invalid UTF-8 and oversized files. New files use UTF-8/LF; edits preserve an existing UTF-8 BOM and uniformly CRLF file when present.

Substring search runs in the agent. Regex matching uses a sandboxed worker with a three-second timeout; unavailable sandbox protection makes regex search unavailable too. Large file reads require line ranges. Tool progress shows filenames, selected ranges/checks, targets, timeout and actual check duration/status.

## 10. Python validation

```text
/check python_compile backup.py src/config.py
/check unittest tests
/check pytest tests/test_backup.py
```

`python_compile` runs the system Python with `-I -m py_compile` on `.py` file targets. It does not prove runtime correctness. The model's default targets are changed Python files. For a manual `/check python_compile` with no changed Python files, the CLI enumerates Python files in the agent workspace.

`unittest` runs discovery in at most one directory. Without a target it uses `tests` when present, otherwise the workspace default discovery location. A report with zero discovered tests is `FAIL`, even if the process exits zero.

`pytest` runs under the system Python. An absent module yields `SKIPPED`. Exit code 5 yields `FAIL` with `no_tests` set. Test failures and sandbox failures are reported separately.

Python changes require a separate `python_compile` check. The agent looks for conventional unittest and pytest files in the project root and under `tests/`. A pytest configuration delegates collection to pytest. For other layouts or an explicit runner selection, set `python_test_check` in the agent configuration for the project, for example in the file selected by `--config`. An applicable result requires a fresh successful run with the selected adapter and targets. Tests execute in disposable snapshots.

```yaml
python_test_check:
  name: pytest
  targets: [specs]
```

## 11. Bash validation

```text
/check bash_syntax scripts/backup.sh bin/deploy
/check shellcheck scripts/backup.sh bin/deploy
```

`bash_syntax` runs trusted `bash -n` independently per file, preserving per-file status/exit code/output. Explicit targets may have any extension. Auto-selection includes `.sh` and Bash shebangs such as `#!/bin/bash`, `#!/usr/bin/bash` and `#!/usr/bin/env bash`. A `#!/bin/sh` file is recommended for ShellCheck without pretending Bash syntax is POSIX validation.

Use ShellCheck after successful Bash syntax validation. Its fixed invocation disables rc discovery and does not enable `-x`; diagnostics preserve line numbers and rule IDs such as `SC2086`. External-source control follows [ShellCheck's documented restriction](https://www.shellcheck.net/wiki/SC1144). Sourced files are not automatically traversed under this policy.

Missing trusted Bash/ShellCheck tools return `SKIPPED`; checker diagnostics return `FAIL`; sandbox initialization failure returns `SANDBOX_ERROR`. Results establish static syntax/analysis only. The agent does not run shell scripts functionally and does not provide Bats or `bash_run`.

## 12. Ansible validation

```text
/check ansible_syntax site.yml playbooks/upgrade.yml
/check ansible_syntax roles/nginx
/check ansible_lint roles/nginx
/check ansible_lint .
```

`ansible_syntax` invokes `ansible-playbook --syntax-check` separately for each recognized playbook/role target. Roles are recognized by directories such as `tasks`, `handlers`, `defaults`, `vars`, `templates`, `files` or `meta`. A file under `roles/nginx/tasks/main.yml` is mapped to `roles/nginx`; it is not treated as a standalone playbook. Arbitrary YAML, such as OpenAPI or CI configuration, is not automatically selected unless the playbook heuristic matches its path/content.

Trusted preparation creates a read-only `/sandbox` metadata mount outside the snapshot's project tree. The generated inventory is:

```ini
[agent_test]
localhost ansible_connection=local
```

`ANSIBLE_CONFIG` points to `/sandbox/ansible.cfg`, and syntax commands explicitly select `/sandbox/inventory`. Configuration fixes forks to one, host key checking to true, retry files to false, and project-local roles/collections paths. A role target gets a generated playbook with `hosts: agent_test`, `gather_facts: false` and a safely quoted role name. The wrapper never appears in the agent workspace.

Ansible checks do not use project production inventory, project `ansible.cfg`, host HOME configuration, SSH-agent sockets or host vault/Ansible secrets. Project-local plugins and collections can still execute untrusted code during validation; they remain subject to the same sandbox. No secret is requested to unlock encrypted dependencies; missing dependencies/keys remain actual diagnostics.

`ansible_lint` accepts recognized playbooks and validated role/roles/project directories. It uses a generated lint config and fixed `--offline` options; [offline mode](https://docs.ansible.com/projects/lint/configuring/) disables requirements installation and schema refresh. Network remains unavailable. Missing installed lint tooling gives `SKIPPED`; missing project dependencies after a checker starts generally give `FAIL` with the original output and rule IDs.

After an Ansible edit, recommendation order is syntax then lint. The agent does not implement normal playbook execution, `--check`, real converge, idempotence, Molecule, containers or SSH targets. A syntax/lint PASS must not be described as a successful deployment.

### JavaScript and HTML checks

```text
/check js_syntax app.js module.mjs index.html
/check js_behavior index.html
```

`js_syntax` is selected automatically for changed `.js`, `.mjs`, `.html` and `.htm` files when a trusted Node.js is available. It parses `.js` as classic JavaScript and `.mjs` as a module. For HTML it parses classic and module inline script tags. Data blocks such as `application/json`, external scripts and inline event attributes are listed as unchecked. A file with zero supported scripts is `SKIPPED`. Syntax diagnostics identify the file and line.

`js_behavior` is an explicit scenario for a self-contained HTML counter built with classic inline scripts. It expects an initial value of 0 at `#value`, then two clicks at `#increment` and one at `#reset`. The assertions check 0 → 1 → 2 → 0 with 100 virtual milliseconds after each click. It runs in a disposable bubblewrap snapshot with a simulated DOM and clock. A missing handler is a failure for this scenario. The result covers these assertions. Real browser behavior, Canvas, audio and performance require separate checks.

## 13. Check results and task statuses

| Check status | Interpretation |
| --- | --- |
| `PASS` | The isolated checker ran successfully. |
| `FAIL` | Started validation returned failure or hit a detected resource/growth condition. |
| `SKIPPED` | The trusted checker or a supported input for the selected check was unavailable. |
| `TIMEOUT` | The check exceeded its duration and descendant termination was verified. |
| `SANDBOX_ERROR` | Protection/startup failed, or termination could not be verified; no validated result. |
| `INVALID_TARGET` | A static check target was unsafe, missing or unrecognized; checker not started. |

Ordinary Python target errors can be returned as `TOOL_ERROR` rather than the static check's `INVALID_TARGET`. Do not treat either as PASS. A resource failure may add `resource_limit` and cgroup event counters. If termination is unverified, `SANDBOX_ERROR` reports quarantine instead of claiming cleanup.

Recorded results include name, status, exit code, duration, stdout/stderr, targets, task revision, timeout/resource details and sandbox metadata. Static aggregates include `files`, `sandboxed` and a static-only message. Multi-target syntax checks use separate snapshots; infrastructure failure or timeout stops the remaining group. Large diagnostics preserve the beginning and end. `/task` shows recorded statuses; `/check` prints the structured result.

The controller supplies `validation_capabilities` before implementation with approved adapters and local tool and isolation prerequisites. Only available checks are offered through `run_check`. Unregistered languages and formats, including Go, Rust, Ruby, Java and unknown extensions, are recorded as `NOT RUN`. Mixed projects still require available checks for the other changed files.

`/acceptance` lists user requests and plan criteria with their saved evidence. Each new check has an ID, a method, explicit targets, input hashes and an actual result. `run_check(requirements=[...])` can link criterion IDs from the controller state. A check confirms its own scope. Evidence with changed inputs is marked `STALE`, and older records without fingerprints are marked `UNVERIFIED`. `COMPLETED` remains the task status. Publication is reported separately for each file.

### Local security warnings and policy

[security_policy setup, rule catalog and seven configuration examples](SECURITY-POLICY.md)

The agent configuration defaults to `security_guidance: "warn"`. Set it to `"off"` or pass `--security-guidance off` to disable analysis. The analyzer runs in a resource-limited process and reads artifacts without executing them. It recognizes these constructions within its supported scope.

- Kubernetes PodSpecs with host PID sharing, privileged containers or hostPath volumes (`K8S_HOST_PID`, `K8S_PRIVILEGED`, `K8S_HOST_PATH`). [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
- Explicit shell calls through `subprocess` and calls to `pickle.loads` (`PY_SUBPROCESS_SHELL`, `PY_PICKLE_LOADS`). [Bandit B602](https://bandit.readthedocs.io/en/latest/plugins/b602_subprocess_popen_with_shell_equals_true.html), [Python pickle](https://docs.python.org/3/library/pickle.html)
- Static `validate_certs: false` options in `uri` and `get_url` tasks (`ANSIBLE_TLS_VALIDATION`). [Ansible URI module](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/uri_module.html)
- Literal `eval` commands with variable expansion in simple shell syntax (`BASH_EVAL_EXPANSION`). [Bash manual](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html)
- Direct `innerHTML` assignments and `document.write` calls in JS and supported inline HTML scripts (`JS_HTML_SINK`). [MDN Trusted Types](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API)

Warnings accompany the saved diff and REVIEW proposals without a separate model request. `/security-review` shows remaining and resolved findings relative to the beginning of each instruction. Dynamic settings, unresolved templates, unsupported grammar and parser limits can produce coverage gaps. Bash and JavaScript rules cover the listed literal forms. JavaScript aliases, computed names, external scripts and data flow are outside the static rules. Ansible checks local YAML tasks and reports indirection such as includes and inherited module defaults.

For mandatory rules, put the agent configuration outside the editable project and select it with `--config`. An example policy for Kubernetes manifests is below.

```yaml
security_guidance: "enforce"
security_policy:
  k8s_host_pid:
    paths: ["manifests/*.yaml"]
    existing: block
    block_draft: false
```

Each selected rule requires nonempty `paths`, `existing` and `block_draft`. Globs match complete, case-sensitive project-relative paths and `*` can also match `/`. `existing: allow` permits a finding at the same semantic location if its severity stays the same or decreases relative to the current original. `existing: block` also rejects existing matches. `block_draft: true` applies the rule when saving to the working copy and compares against the previous draft. Rules outside the mandatory scopes remain advisory.

`/apply` checks the same prepared bytes it will publish, including earlier instructions and resumed sessions. A mandatory match or coverage gap stops the entire set before confirmation or any write to the original. `/security` shows the effective policy. The user sees separate outcomes for a match (`SECURITY_POLICY_VIOLATION`), incomplete coverage (`SECURITY_POLICY_UNVERIFIED`), analyzer failure (`SECURITY_ANALYZER_ERROR`) and an external modification (`APPLY CONFLICT`). The private `security-warnings.jsonl` records metadata about warnings and policy refusals for the active task. Existing response and tool journals keep their own contents.

When executable validation is unavailable, the final Validate/Verify/Review step permits a brief source review: up to four read_file/search_text/get_diff calls per unchanged revision. The controller then offers step completion with limitations or a focused edit for a specific defect already found; further searches and plan expansion are not offered. The counter persists through continuation/compaction; a new revision or user request permits another review. complete_step retains the full report without rejecting completion on report length. Empty reports remain invalid, and observation of the current revision is still required. Search defaults to literal mode; results identify the mode and explain regex-looking empty literal searches. Isolated regex is not offered when its runner is unavailable.

A finished plan with unavailable checks ends as `COMPLETED`, prints `Task completed with validation limitations.`, and persists explicit `NOT RUN` limitations. This is not PASS or proof of working software. Actual FAIL/TIMEOUT/INVALID_TARGET results still require correction; an observed SANDBOX_ERROR still produces BLOCKED.

Task statuses are `ACTIVE`, `COMPLETED`, `LIMIT`, `BLOCKED`, `CANCELLED`, `ERROR` and `REVERTED`. `BLOCKED` means the current revision has a sandbox infrastructure failure. `LIMIT` can be continued with `/continue`; `REVERTED` requires a new task. A skipped optional tool must be reported explicitly, not folded into “all checks passed.”

## 14. Tokens and context occupancy

### Reasoning diagnostics

During a model request, press `r` to cycle `off → stats → full → off`. `w` still toggles general verbosity. In `full`, only new fragments appear. Both keys work without Enter on a POSIX terminal with GNU readline. Use `/reasoning-display [off|stats|full]` to query or set the session mode, and `/reasoning-log [on|off]` to control recording from the next request onward. The existing `/reasoning` and `/thinking` commands still control generation.

Set `reasoning_diagnostics.display` and `reasoning_diagnostics.save` in YAML. The default is `stats` on a terminal and `off` when stdout is redirected. Saving defaults to false. The feature observes only separate reasoning fields emitted by the backend. A server may send text, token counts, both or neither. Statistics report observed text length and timing.

Opt-in recording writes a private `reasoning.txt` under `backups/<task>/responses/<request>/` in the state directory. Each attempt has its own file. Received fragments survive an interrupted request, and `response.json` reports the available metrics. The file may contain code or secrets, and `full` can expose the same material in terminal scrollback. Keep the state directory private and remove the individual file when it is no longer needed. Disabling recording leaves existing files intact.

Before each chat request, the agent prints its response number, model, HTTP timeout and a short summary: the task goal for the first request, recent tool names/paths/check targets for later requests, or a continuation/validation notice. At most three recent tools are listed. This is a description of the request metadata, not the model's reasoning. System prompts, earlier conversation and tool result bodies are not printed in these lines. After a response, elapsed time is shown. The actual backend request still includes the conversation required to perform the task.

Chat uses SSE streaming by default. Every 5 seconds, progress reports elapsed waiting time, event count and received characters, including reasoning. These are not token counts: measured usage comes from the final server usage object when supplied. `--llm-timeout` (600 seconds) limits socket waiting, not the total duration of an active stream. Use `--no-stream` for servers without SSE or stream_options support; network errors are not retried automatically. An ordinary JSON response returned instead of SSE is also accepted. Stream errors or interruption never execute partially received tools. Use `/continue` to proceed, or `/resume` then `/continue` after restarting.

After each model response, the agent prints input/output/total tokens reported by the backend and cumulative task totals. Missing usage is `n/a`; partial totals show how many responses provided that counter. These counts include repeated prompt tokens across model requests and do not represent a monetary invoice.

`/context` also displays message/step/tool/file counts and a rough next-request estimate from UTF-8 JSON bytes divided by four, including tool definitions. This estimate is not a tokenizer measurement and can differ substantially with language and chat template.

Profiles can omit `max_tokens` and `reasoning_budget_tokens` or set either to `auto`. The API request omits those fields. Strata `deep` uses both server defaults. The context window comes from `--context-window`, per-model `context_windows`, backend `context_window`, numeric `context_window`, or server metadata, in that order. The global setting defaults to `auto`.

With a server-managed output limit, both inference modes use only the estimated prompt size for compaction. `compact_threshold_percent` defaults to 80. With a numeric output limit, `legacy` counts the full output limit toward that threshold. `adaptive` checks the estimated input plus the output limit and template overhead against the full window. The compaction summary has its own output limit.

In `--inference-mode adaptive`, planning, research, diagnosis and review start with the full phase limit. Only execution turns without `create_file`, `edit_file`, `set_plan` or `choose_workflow` use the 4,096-token cap. A positive reasoning budget can raise that cap up to the configured phase limit. Explicit `--max-tokens` and `/max-tokens` take precedence. Tool schemas are ordered by name within a turn. Workflow gates still determine which schemas the model receives. The response journal records the inference policy and the generation parameters sent over HTTP in `sent_parameters`.

After `finish_reason=length`, the agent discards the incomplete output and can retry once within the step budget. A reduced limit returns to the phase limit. A full limit can double when the context window is known. Available space after input and template overhead bounds both increases. No extra retry runs without room to grow, with manual limits, when write tools are available, or during workflow recovery or argument repair. The increase applies only to the retry. On survey turns, adaptive planning uses the workflow-selection retry described below instead of increasing the token limit.

The agent can automatically compact up to twice per run, with work tool calls between attempts. Adaptive mode checks that the fixed instructions and the compaction request can fit before starting generation. If the estimate still exceeds the window, the agent stops in `LIMIT` and preserves files and task state. The estimate uses serialized bytes and available usage data. With an unknown window, the server handles capacity. Use `--context-window` to supply the actual capacity.

Unsuccessful writes are counted per path: warn at `repeat_threshold`, stop before attempt `2 × repeat_threshold`. A successful write resets that file’s failure count. Reads, stage transitions and `/continue` do not reset it; a new user message does. Successful distinct edits to a single file are allowed within the total task budget. A third return to the same file content among the last 20 writes stops cyclic rewriting.

LLM diagnostics separately count received reasoning, response text and tool-argument characters (not tokens). During streaming and at completion, interruption or cancellation, diagnostics show started tool names, including incomplete names, without their contents. Call identifiers are excluded from these counts. Zero reasoning characters means no separate reasoning/reasoning_content fields were received: reasoning mixed into content by the server is counted as text. For ordinary JSON, these details are available only after receiving the response. A started call does not imply an executed tool.

A successful write returns the path, revision, bounded diff, changed line ranges and a `diff_complete` flag. For planned work the diff covers that file in the active step. When the preview is partial, use `read_file` for the changed ranges or pass `next_diff_start_char` as `start_char` to `get_diff` for the same file. A complete preview counts as source observation.

After a write, controller state lists which files and ranges still need inspection. `read_file` counts only nonempty ranges from the current file content. Deleted lines require the complete diff for that file in the current step. In a plan, `get_diff` defaults to the last edited file. Set `path` to select a different file and pass back `start_char` to continue a paged diff. The pages must cover the whole diff before it counts as inspected. User `/diff` shows the full task diff.

A successful executed check with current input fingerprints can cover its applicable scope. Source observations and executed checks are reported separately. A step without edits can finish without a new inspection. Older tasks without step metadata use the task baseline and require applicable observations.

### Switching output during execution

In an interactive POSIX terminal, **w** toggles expanded and compact output while the agent runs, including while waiting for the model. Expanded is the default; the choice lasts until process exit. Compact output retains the current step, tools, full step outcomes and check results, errors, final answer and file locations. Detailed token counts, stream diagnostics and per-response timings are hidden; long waits still produce a status every 30 seconds. The toggle does not change model requests, limits or saved conversation. Warnings remain visible.

The hotkey operates within task execution and is unavailable with redirected stdin or without a POSIX terminal. Terminal settings and the previous signal handler are restored on exit, including Ctrl+C. w temporarily serves as the terminal SIGQUIT key; no background reader consumes input.

An empty `list_files` path (`""`) is treated as `"."`, the workspace root.

### Check freshness and mandatory execution before completion

New check results store SHA-256 fingerprints of their snapshot inputs in `inputs`. `python_compile`, `bash_syntax`, `shellcheck`, `js_syntax` and `js_behavior` track their explicit files. Unittest, pytest and Ansible conservatively track the entire visible project tree, including configuration, imports, roles, directories and binary fixtures. Changes, additions or removals invalidate the affected evidence.

Fingerprints are compared against current content, including external changes without an agent revision increment, and survive `/resume`. Old results without fingerprints and inputs unavailable for safe hashing retain revision-based freshness. The final `Validation` line shows latest current results; history remains persisted.

When the only allowed action before completion is a required `run_check` with known targets, the controller runs it directly in both planned and direct work. It consumes one tool call, is logged with `origin=controller`, and uses no model request. The controller recalculates requirements before proceeding and reuses a current PASS after resuming. The model receives short diagnostics for failed checks. `SANDBOX_ERROR` blocks completion and unavailable checks are reported as limitations.

Expected tool rejections, such as missing or ambiguous `old_text`, do not mean task failure. Expanded output shows the diagnostic as a warning; compact output only notes that the agent is refining the call or edit fragment. The model receives the full `TOOL_ERROR` in both modes. I/O failures, workspace boundary violations and final stops remain visible errors.

### Outcome review, observations and argument recovery

set_plan accepts optional acceptance conditions, one observable condition per step. Planning should identify boundary/counterexamples and dependency consistency before implementation; legacy plans fall back to step titles. Known functional defects take priority over independent optional UI polish. prioritize_step(step, defect) promotes an existing pending step, preserving completed outcomes, other steps and acceptance conditions. The user must explicitly request a change in order.

Focused requests use a direct inspect, edit, validate and report loop. An earlier plan is suspended for that request. Ask to continue the remaining steps to return to it. An explicit request to move an existing step is applied before planned inspection or edits. After a successful direct write, two inspections are available for the saved revision. The controller then allows the exact missing check or requests the final answer with the recorded validation limitations. A failed check allows focused repair.

`complete_step` normally finishes a stage after observing the current revision. Use `review=true` for a specific source question that merits separate analysis. The agent retains the report and opens a read-only review using the analysis settings. `submit_review(accepted, findings)` records concrete findings. Rejected source needs a fix. Acceptance completes the step using the retained report. Executed checks are tracked separately in `step_evidence`.

After four successful inspections of unchanged source, the planned workflow permits completion, a focused fix, refinement or reprioritization. A separate review allows up to four additional inspections. Two consecutive workflow rejections trigger one short diagnosis request with the allowed actions and recent evidence.

read_file remembers content hashes and returned line ranges. A fully covered unchanged range returns ALREADY_OBSERVED; purpose must explain a specific missing fact to fetch it again, including source lost through compaction. Content changes invalidate old ranges. Observations, reviews and pending argument recovery survive restart.

The controller removes an empty `old_text_note` from `edit_file` before validating the remaining fields. If the call can be reconstructed by correcting scalar fields, the model gets one focused diagnosis request through `repair_arguments`. The request contains the error, schema, small arguments and known task files. Source text and valid arguments are retained. For an unsupported field or missing source text, the controller requests a fresh call. A failed repair stops the run, and a new user instruction allows another approach.

Private tool-events.jsonl preserves tool results and before/after revisions independently of compacted messages. Compaction retains acceptance, actual checks, review methods and unknowns; model claims must not become executed facts. Console output distinguishes working/original copies, working revision and pending unpublished files. Publication still requires explicit user /apply confirmation.

### Reasoning by phase

Profiles contain analysis for planning/diagnosis and execution for implementation. Each request uses its selected profile section. `/reasoning auto` and `/reasoning manual` have been removed.

`/reasoning ANALYSIS EXECUTION` accepts two levels: off, low, medium, high. `/reasoning high off` requests high analysis and disables execution thinking. With no arguments, /reasoning displays effective settings for both phases. Both edits are validated before application; effort support depends on the backend.

`/thinking on off` toggles thinking independently. `/max-tokens 16384 8192` sets separate response limits. These commands also accept one value for both phases: /thinking off, /max-tokens 8192. /thinking auto is removed. /model and /profile still take one argument because the model/profile is shared by both phases.

fast/balanced/deep use medium/off, high/off and high/high. Both Qwen models use these shared profiles. Applying a profile preserves the selected model. Sampling, reasoning budgets and response limits are configured per section in YAML.

Commands modify process-local settings and mark the profile modified. Reapplying /profile NAME restores loaded configuration. YAML edits require restart. Explicit --max-tokens N overrides both phase limits; /max-tokens A E replaces it with separate limits. Small response caps reduce positive reasoning budgets with answer headroom; actual request settings are displayed. Server reasoning support and budget enforcement must be verified independently.

Legacy flat profiles initially use identical settings for both phases; two-value commands create independent in-memory sections. /resume restores the task, not the previous process's profile settings.

### Planning and incremental execution

Once all steps and mandatory checks are complete, the controller removes tools from the request and requires a final answer. Further tool calls are rejected. At `repeat_threshold`, the agent skips the duplicate and reports the attempt number and remaining budget to the model. Calls count consecutively. Inspections and `run_command` without a transfer path also count across intervening calls on the same revision. Comparison ignores `purpose`. Skipped attempts consume the overall budget. After every 16 calls without confirmed progress, the agent prompts the model to assess the results and shows the remaining tool budget. This applies in all phases, including review and argument repair. Work continues within the overall budget. A successful file change or completed step resets the progress and repeat counters.



In planned work, before writing the model calls `set_plan(steps=[...])` with 1..24 new steps of at most 800 characters each. Build a large single file as a working skeleton followed by focused `edit_file` insertions. Completed steps remain in state. New steps after completion require a user follow-up or a diagnostic failure from an executed check; unavailable checks do not authorize invented verification stages.

In planned work, the controller hides writing tools until a plan exists and rejects calls violating ordering or write size. Call `set_plan`, `split_step` and `complete_step(step_id=..., result=...)` alone. Before `complete_step`, `read_file`, `get_diff` or `run_check` must observe the current revision. Multiple steps may reuse observation of unchanged files; any file revision change requires a new observation. Observation does not prove correctness: final validation gates remain in force. The model still judges whether implementation meets the meaning of the plan.

Immediately after accepting a plan, new steps are printed as a full numbered list in both display modes, without truncation. Appended steps retain continuous numbering; completed history is not printed again. Execution continues automatically.

Start a task with `@plan TEXT` to plan and execute, or `@direct TEXT` for direct work. Requests without a prefix use automatic routing. Use `@plan-only TEXT` to review the plan and acceptance criteria before any edits. `/execute` approves the saved plan. `@replan [REQUIREMENTS]` replaces only unfinished steps after a revised plan is accepted by the controller. Completed steps and edits are preserved. The revised plan waits for `/execute` again, including after `/resume`. A follow-up to a paused plan is treated as additional requirements for revision. Use `/plan-language ru` for Russian descriptions and criteria in newly generated plans, or `/plan-language auto` to leave the choice to the model. For a saved task, regenerate the unfinished portion with `@replan` to apply the new language.

With `--planning-mode adaptive`, a new automatic request starts with a survey. The survey only selects a workflow and uses up to four read-only inspections. The model chooses an explanation, a focused edit, or a plan for dependent outcomes. A task with multiple interacting components calls for a plan even when they share one file. If another file needs a change during focused work, the controller requires a plan before that write and retains the first edit. An unfinished saved plan can be resumed or changed with `@replan`.

If the survey hits `finish_reason=length`, the agent discards the response and retries with `choose_workflow` as the only available tool at the existing phase limit. If this retry also hits the limit, the agent switches to planning. Both transitions survive `/continue` and `/resume` when the request budget runs out.

The route and counters survive `/resume`. Fresh source evidence renews the idle budget. Repeating the same observation with a different stated purpose spends the budget. The adaptive route keeps one tool budget per user instruction across `/continue`. At final review, a focused correction names the observed defect in `defect`. The same correction on the same revision can be attempted once, up to four final-review corrections per instruction.

`/plan` displays completed, active and pending steps, outcomes and the current write size limit. Plan state is persisted and included in planned requests, including after `/resume` or `/compact`. Successful distinct writes do not consume the failed-write limit; failed edits and cyclic returns to previous content are tracked separately.

`split_step(steps=[...])` replaces only the active unfinished step with two or more smaller outcomes within its original scope. Completed outcomes and future steps remain intact; new steps are printed in full. At most 24 pending steps and 24 refinements per user assignment are allowed. Refinement does not reset no-progress counters. Overlong plan items report the item number, actual length and 500-character limit. Before any plan mutation, explicit duplicates of future steps and duplicate new substeps are rejected, ignoring case, whitespace and punctuation. This does not detect arbitrary semantic paraphrases.

The controller selects the available tools and any required check for each request. It uses that same selection to validate tool calls before execution.

### Response journals and drafts

Every request, including /compact, gets a private backups/<task-id>/responses/<number>-<id>/ directory in the state folder, outside the model workspace. events.jsonl flushes received text and arguments as events arrive; its first record contains phase, model and effective parameters without authorization. response.json records accumulated output, status, known usage and failure reason. tool-N.arguments.txt retains even incomplete JSON. A .draft.txt extracts create_file/content or edit_file/new_text when the received string prefix can be decoded. Drafts are diagnostic only and never executed, applied or automatically added to conversation. Reasoning text is omitted.

Join request metadata, response metrics and tool events by `request_id`. The persisted `instruction_id` starts at 1 and advances for each accepted user follow-up. Older states without this field restart numbering at 1. Response metrics include request duration and time to the first streamed fragment carrying text, reasoning or tool data. Missing usage metrics are null. Sum tool durations only where `count_in_totals` is true because argument repair includes its nested tool. Controller rejections before dispatch have status `rejected` and no tool duration.

Expanded mode shows each journal path; interrupted, oversized and length-limited replies also show it in compact mode. Previously lost replies cannot be recovered. An abrupt process kill can leave only events.jsonl; response.json is finalized on normal request exit, including Ctrl+C. Directory permissions are 0700 and the event file is 0600. Artifacts remain until the user removes state. /diff still shows only applied edits.

The legacy `MAX_CREATE_CHARS` and `MAX_REPLACE_CHARS` settings are accepted and ignored with a startup notice.

### Long and truncated responses

The profile and `--max-tokens` or `/max-tokens` determine the response budget. It includes JSON and, on some backends, reasoning. A response may contain one write.

SSE and nonstreaming JSON remain subject to HTTP response, file and edit block limits.

When `edit_file` cannot find a unique anchor, the agent saves `new_text` and returns an `edit_id`. Until resolved, only `read_file`, `search_text`, `retry_edit`, and `discard_edit` are available. `retry_edit(edit_id, old_text)` validates a corrected unique anchor and applies the saved code through the normal review and write path, without regenerating the replacement. Rejected anchors remain remembered across reads. Two failed anchor corrections stop the run; `/continue` does not reset that counter. Abandon defective or obsolete code explicitly with `discard_edit(edit_id, reason)`. Saved edits survive restart and `/compact`; changes to file contents block application until explicit discard. Replacement contents are stored in private task state, outside the project.

On an unchanged revision the agent permits up to three recovery attempts for interrupted writes. It requests a narrower edit or refines the current stage. A successful write renews the recovery budget.

A truncated response is discarded in full. Exhausted retries stop in `LIMIT`. Adjust generation settings if needed and use `/continue`.

Malformed JSON invalidates the batch before execution. For a malformed write, the agent can request one complete call within the recovery budget.

### Context compaction and project instructions

When starting a task, the agent prints `AGENTS.md загружен: <path>` if the file exists at the isolated project root. `/context` reports whether instructions were loaded, their path, the number of skill catalog/instruction messages, the compaction count and the latest archive path. These describe the current task's saved instructions: editing the source file does not automatically reload them.

Choose the history mode at startup. `/context` shows the mode and the number of history messages selected for the model. The response journal records the mode for each request.

| Mode | History sent to the model |
| --- | --- |
| `legacy` | The saved dialogue in full. Use this mode as the comparison baseline. |
| `pruned` | Keeps the older tool exchanges with short placeholders for superseded results and completed reports. |
| `focused` | Selects older exchanges with active skill instructions, relevant source verified against the workspace, or unresolved tool errors. |

Both experimental modes keep exact user instructions, recent complete tool exchanges, and controller state with the current objective and current validation results. Request selection leaves the saved transcript intact. A targeted `read_file` can retrieve a fragment again after its text leaves the request.

Run `/compact` to ask the selected LLM to summarize the current conversation. The request preserves the goal, changed files, failing command, current hypothesis, test results and next exact command, following any `Compact Instructions` in `AGENTS.md`. Summary quality depends on the model.

Compaction sends one copy of the active mode's history followed by the summarization request. The request must fit the context window.

Compaction retains the system prompt, project and skill instructions, exact user requests, and up to six recent message groups within 8 KiB of serialized history. Each tool call batch stays with its results. The actual task state accompanies the summary. The full pre-compaction dialogue goes to `backups/<task-id>/conversation-<uuid>.json` in the state directory. The command prints the archive path.

The command executes no tools and does not automatically continue the task. Use `/context` to inspect the estimated size and `/continue` to proceed; `/resume` restores the saved summary after restart. The compaction request contributes to token statistics. Before/after sizes are JSON UTF-8 bytes, not tokens; the latest measured input count describes the compaction request, while the next-request estimate describes the new context.

Compaction uses `compact_max_tokens` (8,192), `compact_retry_max_tokens` (12,288) and `compact_max_retries` (2). The active profile, explicit token limit and model window constrain each request. An interrupted summary can trigger a retry or local compaction. The agent retains the previous history if a shorter usable context cannot be prepared.

## 15. Security boundaries and configurable limits

Every project checker, including static analysis and regex workers, goes through `SandboxRunner`. It verifies the selected mode, creates a disposable snapshot, sets `no_new_privs` and enters bubblewrap namespaces. Portable mode launches the trusted Python gate directly with per-process `RLIMIT_AS`, `RLIMIT_CPU`, open-file, file-size and core limits. Strict mode starts a sanitized systemd user service and verifies kernel cgroup memory, swap and task limits before bubblewrap. It also verifies the CPU quota when enabled. Only the disposable project, safe system mounts, private HOME/tmp and generated metadata are visible. Checker network is disabled; backend HTTP requests are a separate operation of the agent.

In portable mode the checker is PID 1 of a private PID namespace, so its exit kills remaining namespace descendants; timeout kills the bubblewrap process group, then the launcher and output pipes must close before snapshot removal. Strict mode stops and verifies the whole service cgroup. If termination cannot be verified, the run directory is quarantined and reported. Portable per-process limits do not cap aggregate memory, CPU use or process count. The private `/tmp` has no separate hard quota on bubblewrap 0.6.3. Do not remove quarantined files while processes may still use them.

| Setting or fixed policy | Shipped value / effect |
| --- | --- |
| `http_timeout` | 120 s socket timeout for model discovery and other ordinary HTTP requests. |
| `llm_timeout` | 600 s socket timeout for chat requests; overridden by `--llm-timeout`. |
| `max_agent_steps` / `continue_steps` | 500 / 500; --max-steps, --continue-steps and session commands. |
| `max_tool_calls` / `repeat_threshold` | 500 calls per run budget / 5 repeated identical calls. |
| `max_calls_per_response` | 200 tool calls in one model response. |
| `check_timeout` / `sandbox_wall_timeout` | 120 s; supplied check timeout is clamped. |
| `static_check_timeout` | 60 s maximum per static process. |
| `max_file_bytes` / `max_read_bytes` | 10 MiB file / 1 MiB selected read. |
| `max_list_results` / `max_search_results` | 1000 entries / 200 matches. |
| `max_tool_output_chars` / `static_check_output_max_chars` | 30000; preserve bounded beginning/end. |
| `max_workspace_bytes` / `max_workspace_entries` | 512 MiB copied content / 100000 entries. |
| `sandbox_memory_max_mb` / `sandbox_tasks_max` | 2048 MiB per-process address space in portable mode; 2048 MiB aggregate memory / 64 tasks and no swap in strict mode. |
| `sandbox_require_cpu_quota` | Defaults to `false`. Set to `true` to require and verify the aggregate CPU quota in strict mode. Memory, process and wall-clock limits remain mandatory. |
| `sandbox_cpu_quota_percent` | Aggregate quota when enabled. The default `200` allows the equivalent of two CPU cores. |
| `sandbox_open_files_max` / `sandbox_file_size_max_mb` | 256 open files / 256 MiB per-file resource limit. |
| `sandbox_snapshot_max_mb` | 1024 MiB monitored project snapshot threshold; private `/tmp` has no separate hard quota. |
| `SANDBOX_CORE_DUMPS` | False; launcher sets core limit to zero. |
| `history_length` / `regex_timeout` | 500 history lines / 3 s isolated regex matching. |

Limits are settings in coding_agent.yaml; the model cannot override them. SANDBOX_CORE_DUMPS remains a fixed code policy. Static checks use the selected sandbox mode. `sandbox_env_allowlist` is empty by default; changing it can expose selected host values to non-Ansible checks. Ansible still filters to the controlled environment. `ALLOW_UNSANDBOXED_CHECKS = False` remains a fail-closed safeguard.

`ignore_patterns` excludes `.git`, Python caches, common virtual environments, `node_modules` and editor directories from copies/listings. This is not a general secret-file filter: readable project text may be sent to the configured LLM. Choose the project and backend accordingly.

The filesystem jail assumes no hostile same-UID host process racing its operations. Snapshot growth monitoring is not a hard disk quota. The tool set has no model-visible delete, arbitrary shell, installation or Git mutation operation. Publication is restricted to the user command.

## 16. State, persistence and recovery

On Linux the default state is `${XDG_STATE_HOME:-~/.local/state}/coding-agent`; on Windows path selection uses `LOCALAPPDATA` or `~/AppData/Local`. Secure checks themselves require Linux. New state/run/session directories are created with private permissions. State is plain JSON/files, not encrypted storage.

```text
state/
  coding-agent.log
  current-task.json
  history-<original-project-hash>.json
  editor-history-<original-project-hash>.json
  backups/<task-id>/
    task.json
    <path-hash>.original
  workspaces/<session-id>/
    session.json
    baseline/
    project/
  apply-backups/<apply-id>/
    apply.json
    <path-hash>
  runs/check-<id>/
    workspace/
    sandbox/           # private Ansible or JavaScript check inputs
    started
    cgroup.json        # when the resource gate records it
```

Ordinary run directories are deleted; only active/quarantined directories should remain. Task backups and apply backups are separate. Log rotation uses a 2 MiB threshold and two backup logs. Known backend API keys are redacted, but saved conversation/history contains task text and can contain project content. `debug` enables additional response previews; protect state access and storage.

`current-task.json` identifies the most recently saved task in this state directory. Automatic recovery uses this pointer only when the original project matches and the session contains unapplied files. Sharing one state directory among unrelated projects can replace that pointer. `/resume` also validates the original project and saved isolated path; it rejects a foreign or legacy direct-workspace task. Use separate state directories if independent recent-task pointers are needed.

Recovery after a clean exit:

```bash
python3.8 coding_agent.py --workspace /home/user/projects/demo --state-dir /home/user/.local/state/coding-agent --model your-model-id
```

```text
/task
/diff
/apply
```

Check the startup `Session: RESUMED (unapplied changes)` line before `/apply`. If the earlier agent process is still running, or a fresh copy was explicitly requested, run `/resume` first. To continue the task before publication, inspect `/task` and `/security`, then use `/continue`. `/resume` restores task messages and checks; it does not itself contact the model.

## 17. Practical workflows

### 17.1. A Python feature

Ask for a precise change, behavior and expected test coverage. Review actual modified paths, run compilation and relevant tests, then publish explicitly:

```text
Add --timeout with default 30 to backup.py. Cover the default and explicit value in tests/test_backup.py.
/diff
/check python_compile backup.py tests/test_backup.py
/check unittest tests
/apply
```

### 17.2. A Bash correction

```text
Fix quoting in scripts/backup.sh. Preserve the script's current arguments and exit-code behavior.
/check bash_syntax scripts/backup.sh
/check shellcheck scripts/backup.sh
/diff
/apply
```

If ShellCheck is missing, retain the `SKIPPED` report. Bash syntax success is not a functional backup test.

### 17.3. An Ansible role

```text
Correct the nginx role tasks and add names and fully qualified module names where needed.
/check ansible_syntax roles/nginx
/check ansible_lint roles/nginx
/diff
/apply
```

Use the role directory for syntax. Both checks use the synthetic inventory, not production hosts. Do not infer converge/idempotence from these results.

### 17.4. Reject or abandon changes

Reject an individual REVIEW proposal with Enter or `n`. To abandon all session edits in the copy, use `/revert`; to remove the whole session and exit, use `/discard`. `/quit` preserves the copy; pending edits reconnect automatically on the next matching startup.

## 18. Verification and architecture sources

```bash
python3.8 -B coding_agent.py --self-test
```

Tests use temporary fixtures inside the current directory, so it must be writable. They require no LLM server. Unit tests exercise path validation, edits/backups, schemas, iteration limits, API normalization, statistics, workspace publication, static command construction and metadata/environment cleanup. Real checker/namespace/resource tests run only when the installed tools and verified sandbox are available. Review the skip reasons instead of interpreting a successful test suite as complete integration coverage.

The release environment lacks user-service `cpu.max` and `ansible-lint`; live integration checks are skipped there. This guide does not claim those checks passed.

Six architecture sources live in [diagramms](diagramms): [components](diagramms/components.puml), [classes](diagramms/classes.puml), [workspace lifecycle](diagramms/workspace-lifecycle.puml), [sandbox sequence](diagramms/sandbox-sequence.puml), [agent loop](diagramms/agent-loop.puml) and [static validation](diagramms/static-validation.puml). Each file contains one PlantUML diagram and has a corresponding `-ru.puml` translation. Use an installed PlantUML renderer/editor to view them; rendering is not part of agent runtime.

Source docstrings use `EN:` and `RU:` purpose sentences with shared `Args / Аргументы`, `Returns / Результат` and `Errors / Ошибки` sections. They describe argument types/meaning, results and expected error handling. Trust-boundary comments explain atomic publication, descriptor-relative copying, environment cleanup, descendant termination and approximate token accounting in both languages.

## 19. Troubleshooting

| Symptom | Action |
| --- | --- |
| Backend connection/HTTP error | Verify `backends` URL, network access, credentials and server process; restart after configuration edits. REPL remains available. |
| `BACKEND_TIMEOUT` while the model is generating | Check the reported limit and elapsed time. Restart with a larger `--llm-timeout`, then `/resume` and `/continue`; the timeout concerns HTTP waiting, not project validation. |
| Model not found or model selection requested | Run `/model` and select an actual ID; update `llm_profiles` aliases. |
| Answers describe actions but no tools run | Verify the model's function-calling template/parser on the server; inspect `/tools`. |
| `bubblewrap ... no trusted ... executable` | Ensure the selected executable is already installed, root-owned and under trusted system directories; no automatic installation is attempted. |
| A required cgroup controller is unavailable in strict mode | For a missing CPU controller, use `sandbox_require_cpu_quota: false`. Missing memory or PID controllers still block strict mode. |
| User systemd manager unavailable in strict mode | Use `--sandbox portable`, or check the user manager/bus and runtime environment if strict mode is required. |
| Trusted system Python required | Launch with a system interpreter under `/usr`, rather than a HOME/venv runtime. |
| `SKIPPED` | The external static checker is absent or untrusted. It was not run and is not PASS. |
| `INVALID_TARGET` / path violation | Use an existing safe relative path; choose a recognized playbook or role for Ansible syntax. |
| pytest import failure | pytest is absent from the sandbox-visible system Python; project `.venv` is not a fallback. |
| `TIMEOUT` / resource limit | Inspect diagnostics and limits. Check the project before increasing bounded source settings. |
| `EDIT_FAILED` | Read the current file; use an exact block that matches once. |
| `APPLY CONFLICT` | Original changed after the source fingerprint. Compare copy/original and start a fresh session or reconcile manually; no force-apply is provided. |
| Apply failed after some files | Inspect listed applied paths, backup directory and `apply.json` before recovery. |
| Resume rejected | Use the same original and state directory; a discarded/foreign session cannot be attached. |
| Context limit unknown | Set `--context-window` or per-model `context_windows`; the estimate is not exact tokenization. |
| No arrows/TAB/history | Use an interactive terminal and a Python with readline; piped input uses the plain input path. |
| Quarantine reported | Inspect the reported service/run location and verify termination before cleanup; never assume the snapshot was removed. |

## 20. Scope and release information

Version `1.5.2` is defined by `APP_VERSION`, shown in the normal startup banner and log and available through `--version`. Release records are [CHANGELOG.md](CHANGELOG.md) and [CHANGELOG-ru.md](CHANGELOG-ru.md); licensing is [MIT](LICENSE).

The agent does not implement automatic dependency installation, deployment, arbitrary shell execution, functional Bash runs, full Ansible converge/idempotence, container/VM orchestration, Git mutation or automatic conversation compaction. Use the approved tool results to judge what was actually validated, and `/apply` to decide which copy changes reach the original.
