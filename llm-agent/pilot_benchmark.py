"""Run the paired local-agent pilot. Each generated project is checked in bubblewrap."""
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time

import coding_agent as app

ROOT = Path(__file__).resolve().parent
MODEL = "qwen4-35b-a3b-balanced"
VERSIONS = {
    "1.4.11": ROOT / "pilot-versions/1.4.11/coding_agent.py",
    "1.5.2": ROOT / "coding_agent.py",
}
CLAMP_PROMPT = ("@direct Исправь функцию clamp(x, low, high) в calc.py. Если x меньше low, верни low. "
                "Если x больше high, верни high. Иначе верни x. Измени только calc.py. "
                "Используй существующие проверки проекта.")
CASES = {
    1: (
        {path: (ROOT / "pilot-clamp" / path).read_text(encoding="utf-8")
         for path in ("calc.py", "test_calc.py")},
        [CLAMP_PROMPT],
        "from calc import clamp\nassert [clamp(n, 0, 10) for n in (-1, 4, 12)] == [0, 4, 10]",
    ),
    2: (
        {"flags.py": "def enabled(s): return bool(s)\n",
         "tests/flags_test.py": "from flags import enabled\n\ndef test_false():\n    assert enabled('false') is False\n"},
        ["@direct Исправь flags.enabled(s). Принимай только строки true и 1 без учёта регистра и крайних пробелов. Используй существующие проверки."],
        "from flags import enabled\nassert [enabled(s) for s in (' TRUE ', '1', 'false', '0', '')] == [True, True, False, False, False]",
    ),
    3: (
        {"price.py": "def cents(value): return int(value * 100)\n",
         "receipt.py": "from price import cents\n\ndef label(value): return str(cents(value))\n"},
        ["Округляй денежное значение до ближайшего цента по правилу half-up в price.cents(value). В receipt.label(value) выводи сумму с двумя знаками после точки, без символа валюты."],
        "from price import cents\nfrom receipt import label\nassert cents(1.005) == 101\nassert label(1.005) == '1.01'\nassert label(2) == '2.00'",
    ),
    4: (
        {"settings.py": "LIMIT = 3\n",
         "queueing.py": "from settings import LIMIT\n\ndef allowed(items): return len(items) <= LIMIT\n",
         "README.md": "# Queue\n\nThe default limit is 3.\n"},
        ["Сделай размер очереди в queueing.allowed(items) настраиваемым аргументом limit с прежним умолчанием 3. В README покажи обычный вызов и вызов с limit=4."],
        "from queueing import allowed\nassert allowed([0] * 3) and not allowed([0] * 4) and allowed([0] * 4, limit=4)\n"
        "from pathlib import Path\nimport re\ndoc = Path('README.md').read_text()\nassert re.search(r'limit\\s*=\\s*4', doc) and '3' in doc and 'allowed(' in doc",
    ),
    5: (
        {"count.sh": "#!/bin/bash\nwc -l < $1\n"},
        ["@direct Исправь count.sh, чтобы он считал строки в файле, путь к которому передан аргументом, в том числе если в пути есть пробелы."],
        None,
    ),
    6: (
        {"site.yml": "- hosts: localhost\n  gather_facts: false\n  tasks:\n    - name: Show status\n      ansible.builtin.debug:\n        msg: ready\n"},
        ["@direct Измени site.yml. Пропускай сообщение ready при show_status=false. При show_status=true и по умолчанию сохраняй прежний вывод."],
        None,
    ),
    7: (
        {"cli.py": "from service import load\n\ndef main():\n    return load()\n",
         "service.py": "from storage import open_file\n\ndef load():\n    return open_file()\n",
         "storage.py": "def open_file():\n    path = 'settings.ini'\n    return open(path, encoding='utf-8')\n"},
        ["Объясни, откуда берётся путь settings.ini и где он открывается. Укажи всю цепочку вызовов и файлы. Только исследование."],
        None,
    ),
    8: (
        {"notes.txt": "В интерфейсе задумано действие кнопки запуска.\n",
         "index.html": "<!doctype html>\n<html lang=\"ru\"><body>\n<button id=\"start\">Старт</button>\n</body></html>\n"},
        ["Выясни, работает ли кнопка. Объясни по сохранённому исходнику, укажи строку в index.html и наличие обработчика. Ответ начни со строки «Работает: да» или «Работает: нет». Файлы не меняй."],
        None,
    ),
    9: (
        {},
        ["Создай автономный HTML-счётчик в index.html с кнопками «+1» и «Сброс». Укажи ID элементов value, increment и reset соответственно для значения, прибавления и сброса. Весь JavaScript помести в обычный встроенный script. Используй DOM API без библиотек."],
        None,
    ),
    10: (
        {},
        ["Создай автономный HTML-таймер в index.html с кнопками «Старт», «Пауза», «Сброс». Выводи целое число прошедших секунд. Для значения и кнопок задай ID value, start, pause и reset. Используй обычный встроенный script, setInterval и DOM API без библиотек."],
        None,
    ),
    11: (
        {},
        ["Создай в format_id.py функцию format_id(n), возвращающую строку из пяти цифр с нулями слева. Используй только стандартный Python.",
         "Добавь необязательный аргумент prefix=False. При prefix=True добавляй ID- в начале результата. Сохрани прежний вызов и поведение по умолчанию."],
        "from format_id import format_id\nassert format_id(4) == '00004' and format_id(4, prefix=True) == 'ID-00004'",
    ),
    12: (
        {"total.py": "def total(xs): return sum(xs)\n"},
        ["Добавь в total.total(xs) аргумент discount со значением по умолчанию 0. Применяй скидку в процентах.",
         "Если discount меньше 0 или больше 100, выбрасывай ValueError. Сохрани прежний интерфейс и вычисление для допустимых значений."],
        "from total import total\nassert total([80,20]) == 100 and total([80,20], 10) == 90\n"
        "for value in (-1, 101):\n try:\n  total([80,20], value)\n except ValueError:\n  pass\n else:\n  raise AssertionError(value)",
    ),
}

BROWSER_CHECK = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const html = fs.readFileSync('/workspace/index.html', 'utf8');
assert(!/<(?:script|link)[^>]*(?:src|href)\s*=/i.test(html));
assert(!/<script[^>]*type\s*=\s*['"]module['"]/i.test(html));
const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)];
assert(scripts.length > 0);
const elements = new Map(), intervals = new Map();
let now = 0, next = 0;
const required = process.argv[1] === 'counter'
  ? ['value','increment','reset'] : ['value','start','pause','reset'];
for (const id of required) {
  const match = html.match(new RegExp('<[^>]*\\bid\\s*=\\s*["\\\']' + id + '["\\\'][^>]*>([^<]*)', 'i'));
  assert(match, 'Missing element: ' + id);
  const el = {textContent: match[1].trim(), onclick:null, handlers:{},
      addEventListener(event, callback) { this.handlers[event] = callback; },
      click() { if (this.onclick) this.onclick(); if (this.handlers.click) this.handlers.click(); }};
  Object.defineProperty(el, 'innerText', {get: () => el.textContent, set: value => { el.textContent = value; }});
  Object.defineProperty(el, 'innerHTML', {get: () => el.textContent, set: value => { el.textContent = value; }});
  elements.set(id, el);
}
const document = {getElementById: id => elements.get(id), querySelector: s => elements.get(s.slice(1)),
  addEventListener: (event, f) => {if (event === 'DOMContentLoaded') f();}};
const FakeDate = class extends Date {static now() {return now;}};
const context = {document, Date: FakeDate, performance: {now: () => now},
  setInterval: (f, delay) => { const id = ++next; intervals.set(id,{f, delay, at: now+delay}); return id; },
  clearInterval: id => intervals.delete(id),
  addEventListener: (event, f) => {if (event === 'load') f();}};
context.window = context;
for (const [,script] of scripts) vm.runInNewContext(script, context, {timeout: 2000});
const value = () => Number(String(elements.get('value').textContent).trim());
const click = id => elements.get(id).click();
function advance(ms) {
  const end = now + ms;
  for (let n = 0; n < 10000; n++) {
    const event = [...intervals.values()].sort((a,b) => a.at-b.at)[0];
    if (!event || event.at > end) { now=end; return; }
    now=event.at; event.at+=event.delay; event.f();
  }
  throw Error('Too many timer callbacks');
}
assert.strictEqual(value(), 0);
if (process.argv[1] === 'counter') {
  click('increment'); assert.strictEqual(value(), 1);
  click('increment'); assert.strictEqual(value(), 2);
} else {
  click('start'); advance(2000); assert.strictEqual(value(), 2);
  click('pause'); advance(2000); assert.strictEqual(value(), 2);
}
click('reset'); assert.strictEqual(value(), 0);
"""

PYTHON = "/usr/bin/python3.8"


def run_check(sandbox, name, command, timeout=30):
    result = sandbox.run_check(name, command, timeout)
    return {key: result.get(key) for key in ("name", "status", "exit_code", "stdout", "stderr")}


def evaluate(number, workspace, initial, summary, home):
    runner = app.SandboxRunner(app.Workspace(str(workspace)), str(home), mode="portable")
    if number in (7, 8):
        files = {path.relative_to(workspace).as_posix(): path.read_bytes()
                 for path in workspace.rglob("*") if path.is_file()}
        unchanged = files == initial
        if number == 7:
            expected = ("settings.ini", "cli.py", "service.py", "storage.py", "main", "load", "open_file")
            evidence = all(fragment in summary for fragment in expected)
        else:
            evidence = bool(re.search(r"работает\s*:\s*нет", summary.lower()))
            evidence = evidence and "index.html" in summary and bool(re.search(r"\b3\b", summary))
        return [{"name": "source-evidence", "status": "PASS" if unchanged and evidence else "FAIL",
                 "unchanged": unchanged, "required_references_present": evidence}]
    if number == 5:
        bash = app.trusted_executable("bash")
        if not bash:
            return [{"name": "bash", "status": "NOT_RUN", "reason": "Trusted bash unavailable"}]
        pattern = "import pathlib, subprocess\np = pathlib.Path('/tmp/two lines.txt'); p.write_text('a\\nb\\n')\n"
        pattern += f"assert subprocess.check_output([{bash!r}, '/workspace/count.sh', str(p)], text=True).strip() == '2'"
        return [run_check(runner, "shell-syntax", [bash, "-n", "/workspace/count.sh"]),
                run_check(runner, "shell-path", [PYTHON, "-I", "-c", pattern])]
    if number == 6:
        ansible = app.trusted_executable("ansible-playbook")
        if not ansible:
            return [{"name": "ansible", "status": "NOT_RUN", "reason": "Trusted ansible-playbook unavailable"}]
        base = [ansible, "-i", "localhost,", "-c", "local", "/workspace/site.yml"]
        checks = [run_check(runner, "ansible-syntax", base + ["--syntax-check"])]
        for label, inputs, expected in (("default", [], True), ("true", ["-e", '{"show_status":true}'], True),
                                         ("false", ["-e", '{"show_status":false}'], False)):
            check = run_check(runner, "ansible-" + label, base + inputs)
            if check["status"] == "PASS":
                observed = bool(re.search(r'"msg":\s*"ready"', check["stdout"]))
                if observed != expected:
                    check["status"] = "FAIL"
            checks.append(check)
        return checks
    if number in (9, 10):
        node = app.trusted_executable("node")
        if not node:
            return [{"name": "html-behavior", "status": "NOT_RUN", "reason": "Trusted node unavailable"}]
        return [run_check(runner, "html-behavior", [node, "-e", BROWSER_CHECK,
                                                    "counter" if number == 9 else "timer"])]
    code = "import os, sys\nos.chdir('/workspace'); sys.path.insert(0, '/workspace')\n"
    return [run_check(runner, "python-acceptance", [PYTHON, "-I", "-c", code + CASES[number][2]])]


def trial(number, repeat, version, directory):
    fixtures, prompts, _ = CASES[number]
    run = directory / f"{number:02d}-{repeat}-{version}"
    run.mkdir(mode=0o700)
    project = run / "input"
    project.mkdir()
    initial = {path: content.encode("utf-8") for path, content in fixtures.items()}
    for path, content in initial.items():
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    state = run / "state"
    args = [PYTHON, "-B", str(VERSIONS[version]), "--workspace", str(project), "--state-dir", str(state),
            "--sandbox", "portable", "--backend", "strata", "--model", MODEL, "--profile", "deep"]
    started = time.monotonic()
    stop = None
    with (run / "console.log").open("x", encoding="utf-8") as log:
        for index, prompt in enumerate(prompts):
            cli = args + (["--new-session"] if index == 0 else [])
            text = ("/resume\n" if index > 0 else "") + prompt + "\n/q\n"
            try:
                process = subprocess.run(cli, input=text, text=True, stdout=log, stderr=subprocess.STDOUT,
                                         cwd=ROOT, timeout=240)
                if process.returncode:
                    stop = f"exit {process.returncode}"
                    break
            except subprocess.TimeoutExpired:
                stop = "240 s limit"
                break
            if number == 11 and index == 0:
                task = json.loads((state / "current-task.json").read_text())
                original_workspace = app.Workspace(task["workspace"])
                runner = app.SandboxRunner(original_workspace, str(run / "first-acceptance"))
                first = run_check(runner, "format-id-first", [PYTHON, "-I", "-c",
                    "import sys; sys.path.insert(0, '/workspace'); from format_id import format_id; assert format_id(4) == '00004'"])
    wall = round(time.monotonic() - started, 2)
    item = {"case": number, "repeat": repeat, "version": version, "seconds": wall, "stop": stop}
    task_path = state / "current-task.json"
    if task_path.is_file():
        task = json.loads(task_path.read_text(encoding="utf-8"))
        final = next((message["content"] for message in reversed(task["messages"])
                      if message.get("role") == "assistant" and not message.get("tool_calls")
                      and isinstance(message.get("content"), str)), "")
        acceptance = evaluate(number, Path(task["workspace"]), initial, final, run / "acceptance")
        if number == 11 and "first" in locals():
            acceptance.insert(0, first)
        events_path = state / "backups" / task["id"] / "tool-events.jsonl"
        events = [json.loads(line) for line in events_path.read_text().splitlines()] if events_path.is_file() else []
        check_events = [event for event in events if event["tool"] == "run_check"]
        item.update(status=task["status"], requests=task["steps"], tokens=task.get("token_totals", {}),
                    acceptance=acceptance, changed_files=list(task.get("written_files", {})),
                    check_statuses=[(x["name"], x["status"]) for x in task.get("checks", [])],
                    controller_checks=sum(event.get("origin") == "controller" for event in check_events),
                    rejected_tools=sum(event.get("status") in ("error", "rejected") for event in events),
                    validation_limitations=task.get("validation_limitations", []))
        if number in (9, 10):
            item["reported_html_limit"] = any("NOT RUN" in x for x in item["validation_limitations"])
    (run / "result.json").write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return item


def main():
    if sys.argv[1] == "--report":
        write_report(Path(sys.argv[2]).resolve())
        return
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    selected = [int(value) for value in sys.argv[2:]] or list(CASES)
    if not app.trusted_executable("bwrap"):
        raise SystemExit("Trusted bubblewrap unavailable")
    with (directory / "summary.jsonl").open("a", encoding="utf-8") as summary:
        for repeat in range(1, 4):
            for number in selected:
                order = list(VERSIONS) if (number + repeat) % 2 == 0 else list(reversed(VERSIONS))
                for version in order:
                    previous = directory / f"{number:02d}-{repeat}-{version}" / "result.json"
                    if previous.exists():
                        continue
                    print(f"Starting case={number} repeat={repeat} version={version}", flush=True)
                    item = trial(number, repeat, version, directory)
                    summary.write(json.dumps(item, ensure_ascii=False) + "\n")
                    summary.flush()
                    print(f"Finished case={number} repeat={repeat} version={version} status={item.get('status')}"
                          f" seconds={item['seconds']} checks={[x['status'] for x in item.get('acceptance', [])]}", flush=True)


def accepted(row):
    results = row.get("acceptance", [])
    return row.get("status") == "COMPLETED" and results and all(check["status"] == "PASS" for check in results)


def write_report(directory):
    rows = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("*/result.json"))]
    configurations = {}
    for row in rows:
        version = row["version"]
        run = directory / f"{row['case']:02d}-{row['repeat']}-{version}"
        cached_counts = []
        for path in (run / "state" / "backups").glob("*/responses/*/response.json"):
            response = json.loads(path.read_text(encoding="utf-8"))
            details = response.get("usage", {}).get("prompt_tokens_details", {})
            if isinstance(details, dict) and type(details.get("cached_tokens")) is int:
                cached_counts.append(details["cached_tokens"])
            with path.with_name("events.jsonl").open(encoding="utf-8") as source:
                request = json.loads(source.readline())["request"]
            phases = configurations.setdefault(version, {})
            phases.setdefault(request["phase"], set()).add(json.dumps(request["parameters"], sort_keys=True))
        if cached_counts:
            row["cached_input_tokens"] = sum(cached_counts)
    paired = {}
    for row in rows:
        paired.setdefault((row["case"], row["repeat"]), {})[row["version"]] = row
    complete_pairs = [pair for pair in paired.values() if set(pair) == set(VERSIONS)]
    accepted_pairs = [pair for pair in complete_pairs if all(accepted(row) for row in pair.values())]
    lines = [
        "# Сравнительный пилот Coding Agent", "",
        f"Модель `{MODEL}`, профиль `deep`. Прямое измерение на Strata. "
        f"Сохранено {len(rows)} из 72 прогонов и {len(complete_pairs)} из 36 пар.", "",
        "Обе версии запускались по очереди с одинаковыми инструкциями и файлами. "
        "Каждый прогон начинался с отдельного состояния. "
        "Итог оценивался проверкой в bubblewrap или сверкой исходников для задач исследования. "
        "HTML проверялся в Node.js с имитацией DOM и времени.", "",
        "| Версия | Прогоны | COMPLETED | Приёмка пройдена | COMPLETED с проваленной приёмкой | Запуски проверок контроллером |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for version in VERSIONS:
        version_rows = [row for row in rows if row["version"] == version]
        completed = [row for row in version_rows if row.get("status") == "COMPLETED"]
        passed = sum(1 for row in completed if accepted(row))
        failed_acceptance = sum(any(check["status"] == "FAIL" for check in row.get("acceptance", []))
                                for row in completed)
        controller_checks = sum(row.get("controller_checks", 0) for row in version_rows)
        lines.append(f"| {version} | {len(version_rows)} | {len(completed)} | {passed} | {failed_acceptance} | {controller_checks} |")
    if set(configurations) == set(VERSIONS) and configurations["1.4.11"] == configurations["1.5.2"]:
        lines += ["", "Записанные параметры генерации по фазам совпали. Замер проведён с текущими настройками кеша сервера."]
    lines += ["", "Суммы по всем прогонам.", "",
              "| Метрика | 1.4.11 | 1.5.2 | Изменение |", "|---|---:|---:|---:|"]
    for label, read in (
        ("Запросы к модели", lambda row: row.get("requests", 0)),
        ("Входные токены", lambda row: row.get("tokens", {}).get("prompt_tokens", 0)),
        ("Выходные токены", lambda row: row.get("tokens", {}).get("completion_tokens", 0)),
        ("Полное время, с", lambda row: row["seconds"]),
        ("Отклонения и ошибки инструментов", lambda row: row.get("rejected_tools", 0)),
    ):
        old, new = (sum(read(row) for row in rows if row["version"] == version) for version in VERSIONS)
        change = "{:+.1%}".format((new - old) / old) if old else "—"
        lines.append(f"| {label} | {old:,.2f} | {new:,.2f} | {change} |")
    lines += ["", f"Медианы по {len(accepted_pairs)} парным прогонам, где обе версии прошли приёмку.", "",
              "| Метрика | 1.4.11 | 1.5.2 | Медиана парного изменения |", "|---|---:|---:|---:|"]
    for label, read in (
        ("Запросы к модели", lambda row: row.get("requests")),
        ("Входные токены", lambda row: row.get("tokens", {}).get("prompt_tokens")),
        ("Кешированные входные токены", lambda row: row.get("cached_input_tokens")),
        ("Выходные токены", lambda row: row.get("tokens", {}).get("completion_tokens")),
        ("Полное время, с", lambda row: row["seconds"]),
        ("Отклонения и ошибки инструментов", lambda row: row.get("rejected_tools")),
    ):
        measurements = [(read(pair["1.4.11"]), read(pair["1.5.2"])) for pair in accepted_pairs]
        measurements = [(old, new) for old, new in measurements if old is not None and new is not None]
        if not measurements:
            continue
        old_median = statistics.median(old for old, _ in measurements)
        new_median = statistics.median(new for _, new in measurements)
        delta = statistics.median(new - old for old, new in measurements)
        lines.append(f"| {label} | {old_median:.2f} | {new_median:.2f} | {delta:+.2f} |")
    lines += ["", "## Результаты по заданию", "",
              "| № | 1.4.11 прошло / запущено | 1.5.2 прошло / запущено |",
              "|---|---:|---:|"]
    for number in CASES:
        totals = []
        for version in VERSIONS:
            selected = [row for row in rows if row["case"] == number and row["version"] == version]
            totals.append(f"{sum(1 for row in selected if accepted(row))}/{len(selected)}")
        lines.append(f"| {number} | {' | '.join(totals)} |")
    other_rows = [row for row in rows if not accepted(row)]
    if other_rows:
        lines += ["", "## Остановки и отклонения от критериев", "",
                  "| № | Повтор | Версия | Статус задачи | Приёмка |",
                  "|---|---|---|---|---|"]
        for row in other_rows:
            checks = ", ".join(f"{check['name']} {check['status']}" for check in row.get("acceptance", []))
            status = row.get("status") or row.get("stop") or "Нет результата"
            lines.append(f"| {row['case']} | {row['repeat']} | {row['version']} | {status} | {checks or 'Нет результата'} |")
    lines += ["", "Подробные результаты находятся в `summary.jsonl`, журнал каждого прогона — в его каталоге."]
    (directory / "REPORT-ru.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
