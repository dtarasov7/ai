# Elasticsearch exporter dashboards

Дашборды рассчитаны на схему, в которой каждый экземпляр `elasticsearch-exporter`
собирает метрики со всех узлов выбранного Elasticsearch-кластера.

## Переменные

Во всех дашбордах используется единая иерархия фильтров:

`Datasource` → `Job` → `Environment` → `Cluster` → `Exporter instance` →
`Elasticsearch node`.

`Exporter instance` — источник метрик, а не узел Elasticsearch. Узлы выбираются
переменной `name` (`Elasticsearch node`); она поддерживает множественный выбор.
Если label `env` не задан, оставьте `Environment` в значении `All`.

## Агрегация

- Копии одной серии от нескольких exporter instances схлопываются через
  `max without (instance, job, env)`.
- `sum`, `count` и `avg` выполняются после схлопывания копий, поэтому число
  exporter instances не увеличивает значения.
- Кластерные показатели сохраняют label `cluster`. Например, число документов
  считается по индексам после дедупликации, а не суммированием одинакового
  значения от всех exporter instances.
- Метрики JVM, CPU, файловой системы и другие node-метрики сохраняют labels
  `cluster` и `name`, поэтому на одной панели видны все выбранные узлы.

## Импорт

Prometheus выбирается переменной `Datasource`; дополнительный datasource input
при импорте не требуется. Часовой пояс берётся из браузера.

Для повторной нормализации JSON после обновления исходных дашбордов выполните:

```bash
python3 scripts/normalize_dashboards.py
```
