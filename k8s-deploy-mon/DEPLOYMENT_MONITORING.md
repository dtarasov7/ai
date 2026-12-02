# Мониторинг обязательных Deployment

Для одного кластера достаточно локального файла `deployments.yaml`. Каждая пара `namespace` и `name` задаёт обязательный Deployment. Поле `minAvailable` задаёт независимый эксплуатационный минимум. Если его пропустить, проверяются только наличие Deployment и выполнение текущего заказа. Ноль — допустимый явно заданный минимум.

```yaml
deployments:
  - namespace: payments
    name: api
    minAvailable: 2
  - namespace: payments
    name: worker
    minAvailable: 0
  - namespace: monitoring
    name: grafana
```

Генератор запускается локально, ему нужны Python 3 и пакет PyYAML (`python3 -m pip install PyYAML` в вашем виртуальном окружении). Для вычисления правил нужен Prometheus, который собирает kube-state-metrics по данному кластеру. До установки выполните в Prometheus запросы `kube_deployment_spec_replicas` и `kube_deployment_status_replicas_available` для заведомо существующего Deployment. Проверьте, что метки `namespace` и `deployment` содержат namespace приложения и имя Deployment. Для Prometheus, объединяющего несколько кластеров, потребуется добавить идентификатор кластера в список, селекторы и выходные метки. [Метрики Deployment](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/deployment-metrics.md)

## Что показывают правила

У всех рядов метки `namespace` и `deployment`. Генератор выпускает правила только для перечисленных пар.

| Метрика | Значение |
|---|---|
| `required_deployment_present` | 1, если видна метрика заказанных реплик, включая заказ 0. 0, если ряда нет |
| `required_deployment_desired` | Текущий заказ из `spec.replicas`, включая изменения от HPA |
| `required_deployment_available` | Число доступных реплик из статуса Deployment с учётом readiness и `minReadySeconds`. Если исходного ряда нет, значение равно 0 |
| `required_deployment_below_desired` | 1, если доступно меньше текущего заказа, иначе 0 |
| `required_deployment_minimum` | Значение `minAvailable` из списка, если задано |
| `required_deployment_below_minimum` | 1, если доступно меньше заданного минимума, иначе 0 |

Например, при заказе 5, доступных 3 и минимуме 2 сработает только проверка заказа. При заказе 1, доступной 1 и минимуме 2 сработает только проверка минимума. При отсутствии Deployment правила возвращают `present=0` и `available=0`. Сравнения по репликам используют исходные метрики, поэтому при отсутствии объекта срабатывает только алерт о его наличии. Потеря данных kube-state-metrics тоже даёт `present=0` и `available=0`. Настройте отдельный алерт на недоступность сбора и учитывайте область видимости экспортера.

Для таблицы Grafana используйте Instant-запрос `required_deployment_present` в формате Table. Для дополнительных столбцов добавьте Instant-запросы на нужные метрики и объедините строки по паре меток с сохранением строк без совпадений. Пустая ячейка означает отсутствие данных или незаданный минимум.

Для алертов используйте выражения ниже. Сравнения в этой таблице фильтруют ряды, поэтому в выражениях алертов не добавляйте модификатор `bool`. Задержки служат примерами и подбираются с учётом интервала сбора и длительности штатного rollout.

| Событие | Выражение алерта | Пример `for` |
|---|---|---|
| Deployment отсутствует | `required_deployment_present == 0` | 5m |
| Доступно меньше заказа | `required_deployment_below_desired == 1` | 10m |
| Доступно меньше минимума | `required_deployment_below_minimum == 1` | 3m |

## Обычный Kubernetes с Prometheus Operator

Посмотрите, какие namespace и метки правил выбирает ваш экземпляр Prometheus.

```bash
kubectl get prometheus -A
kubectl -n monitoring get prometheus <имя-prometheus> -o yaml
```

В примере namespace для правил — `monitoring`. Выберите его по `spec.ruleNamespaceSelector`, а в `metadata.labels` сгенерированного ресурса укажите метки, удовлетворяющие `spec.ruleSelector`, если они требуются. Пустой селектор правил `{}` выбирает все правила, отсутствующий или `null` не выбирает ни одного. [Селекторы Prometheus Operator](https://prometheus-operator.dev/docs/api-reference/api/)

```bash
python3 generate_deployment_rules.py deployments.yaml --format operator --namespace monitoring > required-deployments.operator.yaml
# При необходимости добавьте в metadata.labels метки вашего ruleSelector.
kubectl apply --dry-run=server -f required-deployments.operator.yaml
kubectl apply -f required-deployments.operator.yaml
```

## Deckhouse

При включённом модуле prometheus используйте кластерный ресурс CustomPrometheusRules. Namespace для него не указывается. [Схема ресурса Deckhouse](https://deckhouse.io/modules/prometheus/cr.html#customprometheusrules)

```bash
kubectl api-resources --api-group=deckhouse.io | grep -i customprometheusrules
python3 generate_deployment_rules.py deployments.yaml --format deckhouse > required-deployments.deckhouse.yaml
kubectl apply --dry-run=server -f required-deployments.deckhouse.yaml
kubectl apply -f required-deployments.deckhouse.yaml
```

## Обычный Kubernetes с Prometheus без оператора

Сгенерируйте обычный файл правил, проверьте его и создайте отдельный ConfigMap в namespace Prometheus (в примере — `monitoring`).

```bash
python3 generate_deployment_rules.py deployments.yaml --format rules > required-deployments.rules.yaml
promtool check rules required-deployments.rules.yaml
kubectl -n monitoring create configmap required-deployments --from-file=required-deployments.rules.yaml --dry-run=client -o yaml | kubectl apply -f -
```

В шаблоне Pod вашего Prometheus добавьте том в `spec.volumes` и точку монтирования в `volumeMounts` контейнера Prometheus. Для Deployment или StatefulSet это поля внутри `spec.template.spec`.

```yaml
# volumes
- name: required-deployments
  configMap:
    name: required-deployments

# volumeMounts
- name: required-deployments
  mountPath: /etc/prometheus/required-deployments
  readOnly: true
```

Добавьте путь в существующий список в `prometheus.yml`, сохранив остальные пути.

```yaml
rule_files:
  - /etc/prometheus/required-deployments/*.rules.yaml
```

Примените обновлённые конфигурацию и шаблон Pod. При следующих изменениях списка повторите генерацию и обновление ConfigMap. Когда обновлённый файл появится в смонтированном каталоге контейнера, перезагрузите конфигурацию Prometheus сигналом SIGHUP или запросом `POST /-/reload`, если включён `--web.enable-lifecycle`. [Загрузка правил Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)

## Проверка после загрузки

В интерфейсе Prometheus откройте страницу Rules и найдите группу `required-deployments`. После успешного вычисления выполните запрос `required_deployment_present`. Для приведённого списка ожидаются три ряда, даже если ни одного из этих Deployment в кластере нет. Сверить заказ и доступность для конкретной строки можно командой:

```bash
kubectl -n payments get deployment api -o custom-columns=NAME:.metadata.name,DESIRED:.spec.replicas,AVAILABLE:.status.availableReplicas
```

После изменения списка заново сгенерируйте и загрузите правила выбранным способом. Для Operator и Deckhouse имя ресурса остаётся прежним, поэтому повторный apply обновляет тот же набор правил.
