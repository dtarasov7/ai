# L4 NetworkPolicy в Cilium — параметры и примеры

Документ описывает ограничения соединений между Pod внутри Kubernetes-кластера по документации Cilium 1.20.5. Версия установленного Cilium неизвестна. Доступность полей и функций нужно сверить с CRD и конфигурацией кластера.

По структуре документ дополняет [справочник L7](cilium-l7-networkpolicy.md). Здесь источники и получатели выбираются средствами L3, а порты и транспортные протоколы ограничиваются на L4.

## 1. Какие возможности охвачены

| Поле | Что задаёт |
| --- | --- |
| `metadata.namespace` | Namespace применения `CiliumNetworkPolicy` |
| `spec.endpointSelector` | Pod, к которым применяется политика |
| `spec.ingress[].fromEndpoints` | Разрешённые источники по селекторам Pod |
| `spec.egress[].toEndpoints` | Разрешённые получатели по селекторам Pod |
| `toPorts[].ports[].port` | Порт назначения, строка с числом или именем |
| `toPorts[].ports[].endPort` | Последний порт диапазона включительно, число |
| `toPorts[].ports[].protocol` | Транспортный протокол |
| `spec.ingressDeny` | Явные запреты входящего трафика |
| `spec.egressDeny` | Явные запреты исходящего трафика |
| `spec.enableDefaultDeny.ingress` | Включение default deny для входящего направления |
| `spec.enableDefaultDeny.egress` | Включение default deny для исходящего направления |

Правила Cilium задаются через `CiliumNetworkPolicy` и `CiliumClusterwideNetworkPolicy`. Стандартный Kubernetes `NetworkPolicy` также поддерживает ограничения L3/L4. Примеры ниже используют ресурсы Cilium. [Обзор политик](https://docs.cilium.io/en/stable/security/policy/index.html)

### 1.1. Источник и получатель

Для соединения `checkout → orders` источник — Pod клиента `checkout`, получатель — Pod сервера `orders`.

| Направление | Источник | Получатель | Где создаётся namespaced-политика |
| --- | --- | --- | --- |
| `ingress` | `fromEndpoints` | `endpointSelector` | В namespace получателя |
| `egress` | `endpointSelector` | `toEndpoints` | В namespace источника |

В обоих направлениях `toPorts` указывает порт получателя. Временный исходящий порт клиента в показанных правилах не задаётся. [Выбор endpoints](https://docs.cilium.io/en/stable/security/policy/layer3/#endpoints-based)

### 1.2. Метки и namespace

В примерах источник работает в namespace `clients` с меткой `app: checkout`, получатель — в `shop` с меткой `app: orders`. Namespace и приложения должны существовать.

Метки Pod у Deployment задаются в `spec.template.metadata.labels`. Метки объекта Deployment и имя Service автоматически не создают метку `app` на Pod.

`endpointSelector` у `CiliumNetworkPolicy` действует внутри namespace самой политики. Namespace удалённой стороны задаётся в `fromEndpoints` или `toEndpoints` через `k8s:io.kubernetes.pod.namespace`. В примерах он указан явно. Селектор только по меткам Pod без явного namespace по умолчанию относится к namespace политики. [Namespace в Cilium](https://docs.cilium.io/en/stable/security/policy/kubernetes/#specifying-namespace-in-endpointselector-fromendpoints-toendpoints)

Каждый пример — самостоятельный вариант. Если применять разрешающие примеры вместе, разрешения складываются. В разделе 7 отдельно показано совместное действие allow и deny.

## 2. Параметры портов и протоколов

| Параметр | Пример | Поведение |
| --- | --- | --- |
| Числовой `port` | `port: "8443"` | Выбор порта назначения |
| Именованный `port` | `port: https` | Выбор порта, объявленного у принимающего Pod |
| `endPort` | `port: "9000"`, `endPort: 9010` | Диапазон 9000–9010 |
| `protocol: TCP` | HTTPS, PostgreSQL | Ограничение TCP-соединений |
| `protocol: UDP` | DNS, UDP-сервис | Ограничение UDP-трафика |
| `protocol: SCTP` | SCTP-сервис | Требуется включённая поддержка SCTP |
| `protocol: ANY` | Один номер для разных транспортов | Протоколы с портами, включая TCP, UDP, SCTP |

Пропущенный или пустой `protocol` действует как `ANY`. Поэтому в примерах транспорт обычно указан явно. Для именованного порта `endPort` не задаётся. Порт проверяется после отображения Service-порта в порт назначения. [Порты Cilium](https://docs.cilium.io/en/stable/security/policy/layer4/)

В API 1.20.5 также перечислены `VRRP`, `IGMP`, `GRE`, `IPIP`, `IPV6`, `ESP`, `AH`. Эти IP-протоколы требуют `--enable-extended-ip-protocols` и используют собственную семантику без транспортных портов. ICMP задаётся через `icmps`, пример приведён в разделе 9. [API PortProtocol](https://pkg.go.dev/github.com/cilium/cilium/pkg/policy/api#PortProtocol)

### 2.1. Один TCP-порт, ingress, TLS между приложениями

Разрешает Pod `checkout` из `clients` подключаться к `orders` в `shop` на TCP 8443.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-tls-ingress
  namespace: shop
spec:
  # Получатель соединения.
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    # Источник соединения.
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            app: checkout
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
```

TLS устанавливают и завершают приложения. Политика разрешает TCP-соединение на выбранный порт. Требование использовать TLS, проверку сертификатов и HTTP-авторизацию реализуют приложения. Само разрешение TCP 8443 допускает любой прикладной протокол, который принимает сервер на этом порту.

### 2.2. Несколько портов для одного получателя

Приложению `worker` разрешены подключения к Pod `database` по TCP 5432 и 6432. Пример предполагает, что оба порта обслуживаются выбранными Pod.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: worker-l4-database-ports
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: worker
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": data
            app: database
      toPorts:
        - ports:
            - port: "5432"
              protocol: TCP
            - port: "6432"
              protocol: TCP
```

### 2.3. Диапазон портов

Сборщику из namespace `monitoring` разрешён доступ к TCP-портам 9000–9010 у `orders`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-port-range
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": monitoring
            app: scraper
      toPorts:
        - ports:
            - port: "9000"
              endPort: 9010
              protocol: TCP
```

### 2.4. Именованный порт и Service

У принимающего Pod должен быть объявлен `containers[].ports[]` с `name: https`, `containerPort: 8443`, `protocol: TCP`. Для Deployment это находится в `spec.template.spec.containers[].ports`. Имя порта политики разрешается по данным принимающего Pod.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: orders
  namespace: shop
spec:
  selector:
    app: orders
  ports:
    - name: https
      port: 443
      targetPort: https
      protocol: TCP
---
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-named-port
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            app: checkout
      toPorts:
        - ports:
            - port: https
              protocol: TCP
```

Клиент обращается на `orders.shop.svc.cluster.local:443`, Service направляет соединение на порт Pod 8443. Числовой вариант политики для этого примера использовал бы `port: "8443"`.

## 3. Egress — источник в endpointSelector

Разрешает `checkout` из `clients` подключаться только к выбранным Pod `orders` на TCP 8443 и обращаться к кластерному DNS по UDP/TCP 53.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-l4-egress-orders
  namespace: clients
spec:
  # Источник соединения.
  endpointSelector:
    matchLabels:
      app: checkout
  egress:
    # Получатель соединения.
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s:k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
            - port: "53"
              protocol: TCP
```

DNS-имена и типы запросов здесь не ограничиваются. Разрешена связь с указанными DNS Pod на порту 53. Метки DNS и путь трафика необходимо сверить, особенно при NodeLocal DNSCache.

Этот пример можно сочетать с ingress из раздела 2.1. Тогда должны пройти обе проверки. Для ответа в рамках разрешённого соединения зеркальное разрешение нового соединения не требуется.

## 4. UDP, ANY и SCTP

### 4.1. UDP к выбранному получателю

Разрешает `sender` передавать UDP-трафик на порт 8125 Pod `metrics` в namespace `monitoring`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: sender-l4-udp-metrics
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: sender
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": monitoring
            app: metrics
      toPorts:
        - ports:
            - port: "8125"
              protocol: UDP
```

Для разрешения нескольких транспортов на одном номере можно заменить `protocol: UDP` на `protocol: ANY`. Для DNS обычно достаточно двух явных записей UDP и TCP, как в разделе 3.

### 4.2. SCTP

Для примера требуется включённая поддержка SCTP, Helm-параметр `sctp.enabled=true`. В Cilium 1.20 эта функция имеет статус beta. При использовании Service его `port` и `targetPort` должны совпадать, поддержка переписывания SCTP-портов ограничена. Остальные ограничения приведены в документации. [SCTP в Cilium](https://docs.cilium.io/en/stable/configuration/sctp/)

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: signaling-l4-sctp
  namespace: telecom
spec:
  endpointSelector:
    matchLabels:
      app: signaling-server
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": telecom
            app: signaling-client
      toPorts:
        - ports:
            - port: "38412"
              protocol: SCTP
```

## 5. Выбор источников и получателей

### 5.1. Namespace и matchExpressions

Разрешает TCP 8443 от `checkout` или `billing` из `clients`, имеющих метку `environment: production`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-source-expressions
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            environment: production
          matchExpressions:
            - key: app
              operator: In
              values:
                - checkout
                - billing
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
```

Пары `matchLabels` и выражения одного селектора выполняются совместно. Несколько элементов `fromEndpoints` или `toEndpoints` задают альтернативные группы Pod. Размещение namespace и приложения в разных элементах списка расширит разрешение на две группы.

### 5.2. ServiceAccount источника и получателя

Выбираются Pod `orders` с ServiceAccount `orders-sa`. Разрешён источник с ServiceAccount `checkout-sa` в `clients`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-serviceaccounts
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
      "io.cilium.k8s.policy.serviceaccount": orders-sa
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
```

Cilium формирует служебную метку ServiceAccount из данных Pod. Такой выбор использует Kubernetes-идентичность и совместим с TLS между приложениями. ServiceAccount назначается через `serviceAccountName`, его следует учитывать вместе с namespace. [ServiceAccount в политиках](https://docs.cilium.io/en/stable/security/policy/kubernetes/#serviceaccounts)

### 5.3. Clusterwide-политика с ограниченной областью

В `CiliumClusterwideNetworkPolicy` namespace выбираемых Pod можно указать в `endpointSelector`. Этот пример действует на `orders` в `shop` и допускает источники из `clients` на TCP 8443.

```yaml
apiVersion: cilium.io/v2
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: orders-l4-clusterwide
spec:
  endpointSelector:
    matchLabels:
      "k8s:io.kubernetes.pod.namespace": shop
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
```

Все Pod из `clients` совпадают с источником этого примера. Для конкретного приложения добавляется его метка или ServiceAccount в тот же селектор.

## 6. Default deny и добавление разрешений

Для namespace `shop` можно явно включить default deny обоих направлений и затем добавить необходимые разрешения отдельными политиками.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: shop-l4-default-deny
  namespace: shop
spec:
  endpointSelector: {}
  enableDefaultDeny:
    ingress: true
    egress: true
  ingress: []
  egress: []
```

Здесь `endpointSelector: {}` выбирает все Pod в `shop`. Для работы приложений потребуются разрешения входящих и исходящих зависимостей, включая DNS и мониторинг. Разрешения добавляются, например, политиками из разделов 2–3 с подходящими namespace и селекторами.

В режиме enforcement `default` первая выбирающая Pod политика с правилами определённого направления обычно включает default deny этого направления. `enableDefaultDeny: false` позволяет отдельной политике не включать этот режим, но другие политики могут его включить. При enforcement `never` фильтрация отключена. [Режимы enforcement](https://docs.cilium.io/en/stable/security/policy/intro/)

## 7. Явные запреты ingressDeny и egressDeny

### 7.1. Разрешить диапазон, запретить один порт внутри него

Сборщику разрешены TCP-порты 9000–9010 у `orders`. Порт 9005 явно запрещён для этого же источника.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-l4-allow-range-deny-port
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": monitoring
            app: scraper
      toPorts:
        - ports:
            - port: "9000"
              endPort: 9010
              protocol: TCP
  ingressDeny:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": monitoring
            app: scraper
      toPorts:
        - ports:
            - port: "9005"
              protocol: TCP
```

Совпавший deny имеет приоритет над allow, включая разрешения других Cilium- и Kubernetes-политик. Политики deny также могут включать default deny направления. Поэтому для ожидаемого разрешённого трафика здесь задан отдельный ingress allow. [Приоритет запретов](https://docs.cilium.io/en/stable/security/policy/deny/)

### 7.2. Запретить исходящий порт к конкретному получателю

Клиенту разрешён TLS-порт 8443 сервиса `orders`, а TCP 8080 к нему явно запрещён.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-l4-deny-plaintext-port
  namespace: clients
spec:
  endpointSelector:
    matchLabels:
      app: checkout
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
  egressDeny:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
```

Это правило ограничивает порты. Соответствие портов HTTP/TLS определяется настройками сервера. Для доступа к Service по DNS следует добавить DNS-разрешение из раздела 3.

## 8. Сочетание правил и границы L4

- Для выбранного направления разрешающие правила объединяются. Широкое разрешение без `toPorts` может открыть все порты соответствующего получателя или источника.
- Пропуск `fromEndpoints` в ingress-правиле с одним `toPorts` разрешает указанный порт для любого источника. Пропуск `toEndpoints` в аналогичном egress-правиле допускает любые назначения на выбранном порту.
- Входящий allow получателя должен сочетаться с исходящим allow источника, если оба направления ограничены.
- L4 разрешает соединение целиком. Методы HTTP, пути URL, SQL-команды и содержимое сообщений проверяются на прикладном уровне.
- TCP-порт 8443 или 443 сам по себе не доказывает использование TLS. TLS и проверку сертификатов обеспечивают приложения.
- Pod за пределами `endpointSelector` определяется остальными политиками и режимом enforcement.

Для Cilium-managed Pod в этом документе используются `fromEndpoints` и `toEndpoints`. Другие способы L3-выбора включают entities, CIDR и Service. При выборе CIDR нужно учитывать особое поведение адресов Pod и узлов. [Способы выбора L3](https://docs.cilium.io/en/stable/security/policy/layer3/)

Поле `serverNames` позволяет дополнительно ограничивать TLS SNI на egress при включённой поддержке L7. Оно анализирует имя из TLS handshake и имеет отдельные условия применения. Обычная L4-фильтрация в примерах использует порты и транспорт. [TLS SNI](https://docs.cilium.io/en/stable/security/policy/layer4/#limit-tls-server-name-indication-sni)

## 9. Дополнение — ICMP и ICMPv6

Для ping нужны ICMP-разрешения. ICMP относится к сетевому уровню и задаётся отдельным полем `icmps`. Разрешение только TCP/UDP не гарантирует прохождение ping.

Этот пример разрешает `checkout` отправлять Echo Request к Pod `orders` по IPv4 и IPv6.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-icmp-orders
  namespace: clients
spec:
  endpointSelector:
    matchLabels:
      app: checkout
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
      icmps:
        - fields:
            - family: IPv4
              type: 8
            - family: IPv6
              type: EchoRequest
```

На принимающей стороне ICMP также должен быть разрешён, если её ingress ограничен. У `fields` задаются `family` и тип сообщения числом либо поддерживаемым именем. [ICMP-политики](https://docs.cilium.io/en/stable/security/policy/layer4/#limit-icmp-icmpv6-types)

## 10. Проверка в целевом кластере

После выбора примера его YAML сохраняют отдельно, например в `selected-policy.yaml`. Проверяют метки Pod, их ServiceAccount и соответствие Service-порта порту назначения.

```bash
kubectl -n clients get pods -l app=checkout --show-labels
kubectl -n shop get pods -l app=orders --show-labels
kubectl -n shop get service orders -o yaml
kubectl explain ciliumnetworkpolicy.spec.ingress.toPorts.ports --recursive
kubectl explain ciliumnetworkpolicy.spec.egressDeny --recursive
kubectl apply --dry-run=server -f selected-policy.yaml
kubectl -n shop get ciliumnetworkpolicy
```

Server-side dry run проверяет ресурс по API кластера. После применения в тестовой среде проверяют принятие политики Cilium и фактические соединения.

| Проверка | Ожидаемый результат |
| --- | --- |
| Выбранный `checkout` → выбранный `orders`, TCP 8443, примеры 2.1 и 3 | Соединение разрешено этими правилами |
| Другой источник → выбранный `orders`, пример 2.1 | Правило не разрешает соединение |
| Выбранный `checkout` → другой получатель, пример 3 | Правило не разрешает соединение, кроме разрешённого DNS |
| Тот же источник и получатель, TCP 8080, пример 2.1 | Правило порта не разрешает соединение |
| Тот же источник и получатель, UDP 8443, пример 2.1 | Правило протокола не разрешает передачу |
| `scraper` → `orders`, TCP 9000 и 9010, пример 7.1 | Разрешены границы диапазона |
| `scraper` → `orders`, TCP 9005, пример 7.1 | Явный deny блокирует соединение |
| Выбранный клиент → кластерный DNS, UDP и TCP 53, пример 3 | Оба транспорта разрешены |

Окончательный результат зависит от всех политик кластера, доступности сервера и маршрута трафика. Для проверки TCP можно использовать клиент приложения или `nc -vz`, для TLS — `openssl s_client` либо штатный HTTPS-клиент. Успешный запуск `nc -u` сам по себе не доказывает доставку UDP, требуется ответ приложения либо наблюдение на принимающей стороне.
