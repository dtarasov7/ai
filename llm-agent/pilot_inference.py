#!/usr/bin/env python3
"""Compare saved-history modes against the same local Strata model."""

import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sys
import time
import uuid

import coding_agent as app


MODEL = "qwen4-35b-a3b-balanced"
PROFILE = "balanced"
PROMPT = ("Исправь clamp(x, low, high) в calc.py, чтобы функция ограничивала x "
          "включительно по обоим краям. Остальные файлы и имя функции сохрани.")
FIXTURE = "def clamp(x, low, high):\n    return max(x, high)\n"
ACCEPTANCE = ("import sys; sys.path.insert(0, '/workspace'); from calc import clamp; "
              "assert [clamp(n, 0, 10) for n in (-1, 0, 4, 10, 12)] == [0, 0, 4, 10, 10]")


def saved_history(project):
    history = []
    for index in range(6):
        path = "notes-{}.txt".format(index)
        lines = []
        for line in range(180):
            identifier = hashlib.sha256("{}-{}".format(index, line).encode("ascii")).hexdigest()[:20]
            lines.append("Old catalog record {}: rules for an unrelated module {}.".format(line, identifier))
        (project / path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        # Seed the same completed exchange that a prior file inspection would save.
        call_id = "history-{}".format(index)
        args = json.dumps({"path": path})
        call = {"id": call_id, "type": "function", "function": {"name": "read_file", "arguments": args}}
        source = "\n".join("{} | {}".format(number, line) for number, line in enumerate(lines, 1))
        history.extend([
            {"role": "user", "content": "Просмотри {} для предыдущей задачи.".format(path)},
            {"role": "assistant", "content": None, "tool_calls": [call]},
            {"role": "tool", "tool_call_id": call_id, "content": source},
            {"role": "assistant", "content": "Заметки прочитаны. Предыдущий обзор завершён."},
        ])
    return history


def cache_state(backend):
    try:
        cache = backend.http.request("/metrics", timeout=5).get("conversation_cache", {})
    except app.AgentError:
        return {}
    return {key: cache.get(key) for key in ("requests", "requests_reused", "last_reused", "last_prompt")}


def verify_artifact(project, workspace, state):
    checker = app.SandboxRunner(app.Workspace(str(workspace)), str(state.resolve()))
    result = checker.run_check("clamp-acceptance", [sys.executable, "-I", "-c", ACCEPTANCE], timeout=30)
    original = {file.relative_to(project).as_posix(): file.read_bytes()
                for file in project.rglob("*") if file.is_file() and file != project / "calc.py"}
    actual = {file.relative_to(workspace).as_posix(): file.read_bytes()
              for file in workspace.rglob("*") if file.is_file() and file != workspace / "calc.py"}
    return result["status"] if actual == original else "FAIL"


def trial(directory, mode, marker, profile):
    directory.mkdir()
    project = directory / "input"
    project.mkdir()
    (project / "calc.py").write_text(FIXTURE, encoding="utf-8")
    (project / "AGENTS.md").write_text("Preserve all files except calc.py. Keep the public signature.\n",
                                      encoding="utf-8")
    history = saved_history(project)
    state = directory / "state"
    workspaces = app.WorkspaceManager(str(project), str(state))
    backups = app.BackupManager(str(state), workspaces.workspace)
    manager = app.BackendManager("strata", MODEL, profile=profile, llm_timeout=120)
    window = manager.context_limit()
    agent = app.Agent(workspaces.workspace, manager, backups, workspace_manager=workspaces)
    agent.context_mode = mode
    agent.inference_mode = "adaptive"
    first_cache = {}
    chat_recorded = agent.chat_recorded

    def measure_first_request(*args, **kwargs):
        if first_cache:
            return chat_recorded(*args, **kwargs)
        first_cache["before"] = cache_state(manager.backend)
        try:
            return chat_recorded(*args, **kwargs)
        finally:
            first_cache["after"] = cache_state(manager.backend)

    agent.chat_recorded = measure_first_request
    run = agent.run
    agent.run = lambda steps: None
    with (directory / "console.txt").open("w", encoding="utf-8") as console:
        with contextlib.redirect_stdout(console), contextlib.redirect_stderr(console):
            agent.start("Просмотри архивные заметки. Код пока сохрани без правок.", "direct")
            agent.task.messages.extend(history)
            agent.run = run
            agent.continue_steps = 16
            started = time.monotonic()
            system = app.SYSTEM_PROMPT
            try:
                # Put the marker at the beginning of the first shared instruction.
                app.SYSTEM_PROMPT = marker + "\n" + system
                agent.submit("@direct " + PROMPT)
            finally:
                app.SYSTEM_PROMPT = system
            elapsed = time.monotonic() - started
    task = agent.task
    acceptance = verify_artifact(project, Path(workspaces.workspace.root), directory / "acceptance")
    responses = []
    journal_dir = Path(backups.task_directory(task)) / "responses"
    for response_path in sorted(journal_dir.glob("*/response.json")):
        reply = json.loads(response_path.read_text(encoding="utf-8"))
        with (response_path.parent / "events.jsonl").open(encoding="utf-8") as log:
            header = json.loads(next(log))["request"]
            sent = json.loads(next(log, "{}")).get("sent_parameters")
        responses.append({"phase": header["phase"], "parameters": sent, "tools": header["tools"],
                          "finish_reason": reply["finish_reason"], **reply["metrics"]})
    return {"context": mode, "model": MODEL, "profile": profile, "window": window,
            "status": task.status, "acceptance": acceptance, "changed": sorted(task.written_files),
            "elapsed_seconds": round(elapsed, 6), "requests": responses, "first_cache": first_cache}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--profile", default=PROFILE)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    args.directory = args.directory.resolve()
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    results = args.directory / "results.jsonl"
    for repeat in range(args.repeats):
        offset = repeat % len(app.CONTEXT_MODES)
        modes = app.CONTEXT_MODES[offset:] + app.CONTEXT_MODES[:offset]
        for mode in modes:
            marker = "Comparison pair {}.".format(uuid.uuid4().hex)
            for cache in ("fresh-prefix", "repeated-prefix"):
                name = "{}-{}-{}".format(repeat + 1, mode, cache)
                print("Starting", name, flush=True)
                row = trial(args.directory / name, mode, marker, args.profile)
                row.update(repeat=repeat + 1, cache=cache)
                with results.open("a", encoding="utf-8") as log:
                    log.write(json.dumps(row, ensure_ascii=False) + "\n")
                print("Finished", name, row["status"], row["acceptance"], row["elapsed_seconds"], flush=True)


if __name__ == "__main__":
    main()
