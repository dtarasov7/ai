# Политика ИБ Coding Agent

`security_policy` задаёт, **какие встроенные правила ИБ обязательны для выбранных файлов**. Агент по-прежнему может предупреждать об остальных находках. Ключ `security_guidance` выбирает режим анализа.

| Режим | При записи в рабочую копию | При `/apply` |
| --- | --- | --- |
| `off` | Анализ артефактов отключён | Политика ИБ не проверяется |
| `warn` (по умолчанию) | Новые и усилившиеся находки показываются вместе с diff | Обязательная проверка ИБ не выполняется |
| `enforce` | Предупреждения и, по отдельному флагу, запрет записи черновика | Весь подготовленный набор проверяется по настроенным правилам до подтверждения |

`/security` показывает действующую конфигурацию анализа и обязательные правила. `/security-review` показывает находки и пробелы в охвате для текущей пользовательской инструкции. Изоляция команд и подтверждение переноса управляются отдельно.

## Откуда берутся правила

Идентификаторы и сообщения объявлены в `SECURITY_RULES`, а логика распознавания находится в `SECURITY_WORKER` в [coding_agent.py](coding_agent.py). Анализ работает локально без запуска проверяемого кода. Ссылки в таблице объясняют основания правил. Агент не скачивает из этих источников правила и не просит модель принять решение о блокировке.

| Идентификатор | Что проверяет |
| --- | --- |
| `K8S_HOST_PID` | `hostPID: true` в поддерживаемом PodSpec. [Kubernetes](https://kubernetes.io/docs/concepts/security/pod-security-standards/) |
| `K8S_PRIVILEGED` | `securityContext.privileged: true` у обычных, init- и ephemeral-контейнеров. [Kubernetes](https://kubernetes.io/docs/concepts/security/pod-security-standards/) |
| `K8S_HOST_PATH` | Том `hostPath` в поддерживаемом PodSpec. Доступ на запись или путь `/` повышает серьёзность. [Kubernetes](https://kubernetes.io/docs/concepts/security/pod-security-standards/) |
| `PY_SUBPROCESS_SHELL` | Явное `shell=True` у распознанных вызовов `subprocess`. [Bandit B602](https://bandit.readthedocs.io/en/latest/plugins/b602_subprocess_popen_with_shell_equals_true.html) |
| `PY_PICKLE_LOADS` | Распознанный вызов `pickle.loads`. Правило проверяет вызов, происхождение данных остаётся вне его охвата. [Документация pickle](https://docs.python.org/3/library/pickle.html) |
| `ANSIBLE_TLS_VALIDATION` | Отключение `validate_certs` в распознанных задачах `uri` и `get_url`. [Ansible](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/uri_module.html) |
| `BASH_EVAL_EXPANSION` | Явный `eval` с подстановкой переменной в простых конструкциях shell. [Bash](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) |
| `JS_HTML_SINK` | Прямое присваивание `innerHTML` и прямой вызов `document.write` в JS и поддерживаемых встроенных скриптах HTML. [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API) |

Чтобы сделать встроенное правило обязательным, добавьте его идентификатор в YAML. Чтобы добавить **новое условие проверки**, требуется изменить код анализатора, зарегистрировать идентификатор и проверить совпадение, безопасный случай и неполный разбор. В текущей версии YAML выбирает готовые правила. Произвольные выражения, плагины и отключение одного встроенного предупреждения через YAML не поддерживаются.

## Как подключить свою политику

1. Скопируйте полный `coding_agent.yaml` в доверенный каталог вне редактируемого проекта. Примеры ниже заменяют только два ключа в этой копии. Остальные настройки сохраните.
2. Запустите агент, например `python3 coding_agent.py --config /путь/к/agent-prod.yaml --workspace /путь/к/проекту`. Конфигурация загружается при запуске. Для другой политики создайте другую полную копию YAML и выберите её через `--config`.
3. Проверьте раздел `artifact_analysis` в выводе `/security`. Для новой политики достаточно перезапустить агент с той же рабочей областью и каталогом состояния. При `/apply` применяется политика текущего запуска, в том числе к ранее сохранённым правкам.

Каждому обязательному правилу нужны три поля.

- `paths` — непустой список шаблонов. Достаточно совпадения с одним из них. Сравнивается полный относительный путь с учётом регистра. `*` может захватывать `/`. Например, `"manifests/*.yaml"` охватывает и `manifests/prod/api.yaml`, а `"manifests/api.yaml"` выбирает ровно один файл. Абсолютные пути и компоненты `..` не допускаются.
- `existing: block` — найденное в подготовленной версии совпадение запрещено, включая уже имевшееся. `existing: allow` — совпадение на том же смысловом месте допустимо, если оно уже было и его серьёзность не выросла. Новый экземпляр того же нарушения всё равно блокируется. При переносе база сравнения берётся из оригинала, при записи черновика — из предыдущей версии в рабочей копии.
- `block_draft: false` — обязательное правило действует при переносе. `block_draft: true` — оно также проверяется перед записью черновика. Для файлов, собираемых по частям, `false` позволяет сохранить неполный черновик. Перенос потребует проверяемого манифеста.

## Примеры политик

### Только предупреждения

```yaml
security_guidance: warn
security_policy: {}
```

### Kubernetes. Строгие правила в production, постепенное устранение hostPath

```yaml
security_guidance: enforce
security_policy:
  k8s_host_pid:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
  k8s_privileged:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
  k8s_host_path:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: allow
    block_draft: false
```

### Python. Старые совпадения допустимы, новые блокируют перенос

```yaml
security_guidance: enforce
security_policy:
  py_subprocess_shell:
    paths: [src/*.py]
    existing: allow
    block_draft: false
  py_pickle_loads:
    paths: [src/*.py]
    existing: allow
    block_draft: false
```

### Ansible. Блокировать запись черновика для задач выбранной роли

```yaml
security_guidance: enforce
security_policy:
  ansible_tls_validation:
    paths: [roles/download/tasks/*.yml, roles/download/tasks/*.yaml]
    existing: block
    block_draft: true
```

### Bash и HTML. Два правила с разными областями

```yaml
security_guidance: enforce
security_policy:
  bash_eval_expansion:
    paths: [scripts/deploy.sh]
    existing: block
    block_draft: false
  js_html_sink:
    paths: [web/*.js, web/*.mjs, web/*.html]
    existing: block
    block_draft: false
```

### Отключить запрет hostPID, оставив запрет привилегированных контейнеров

```yaml
security_guidance: enforce
security_policy:
  k8s_privileged:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
```

### Отключить локальный анализ целиком

```yaml
security_guidance: 'off'
security_policy: {}
```

Чтобы убрать обязательность одного правила, удалите только его запись. В примере Kubernetes после удаления `K8S_HOST_PID` и `K8S_HOST_PATH` обязательным остаётся `K8S_PRIVILEGED`. Удалённые правила по-прежнему могут давать предупреждения. Если удалили последнее обязательное правило, смените режим на `warn` или `off`. Для временной паузы можно оставить YAML как есть и запустить агент с `--security-guidance warn` или `--security-guidance off`. Флаг меняет режим текущего запуска.

При `SECURITY_POLICY_VIOLATION` исправьте указанную конструкцию. При `SECURITY_POLICY_UNVERIFIED` проверьте причину пробела. Например, неразвёрнутый Helm-шаблон в обязательной области может потребовать переноса политики на проверяемые манифесты или явного выбора других путей. `SECURITY_ANALYZER_ERROR` означает сбой самого анализатора. Во всех трёх случаях отказ на `/apply` происходит до записи любого файла набора.

Политики разных проектов уже можно держать в отдельных полных YAML-файлах. Вынос логики распознавания в подключаемые файлы изменил бы архитектуру однофайлового агента. Для текущей задачи достаточно разделения между кодом встроенных проверок и внешней конфигурацией их применения.
