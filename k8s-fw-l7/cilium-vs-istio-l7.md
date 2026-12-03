# Cilium и Istio AuthorizationPolicy для фильтрации L7 между Pod

Сравнивается внутрикластерный трафик Kubernetes. В каждом примере приведены варианты Cilium и Istio в sidecar-режиме. Рассматриваются Cilium 1.20.5 и Istio 1.32. Версии установленного ПО нужно сверить перед применением.

## Условия сравнения

Для Cilium HTTP-примеры используют HTTP между приложениями и включённую поддержку L7. Если требуется TLS без Istio, соединение устанавливают и завершают сами приложения в Pod. В этой схеме Cilium ограничивает соединения на L3/L4, а проверку HTTP-методов и путей выполняет приложение после расшифровки.

Для Istio приложения используют HTTP, а mTLS между Pod обеспечивают sidecar Istio. Участок между приложением и его sidecar внутри Pod использует HTTP. Входящий mTLS обязателен через `PeerAuthentication` с `STRICT`. Исходящий mTLS должен быть включён, например через штатный auto mTLS без переопределений, отключающих шифрование. [Конфигурация TLS в Istio](https://istio.io/latest/docs/ops/configuration/traffic-management/tls-configuration/) · [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)

| Свойство | Cilium | Istio AuthorizationPolicy |
| --- | --- | --- |
| Ресурс с L7-правилами | `CiliumNetworkPolicy` | `AuthorizationPolicy` |
| Получатель в ingress-примерах | `endpointSelector` и namespace политики | `selector.matchLabels` и namespace политики |
| Источник | `fromEndpoints`, метки Pod, namespace, ServiceAccount | `rules.from.source`, например mTLS principal или namespace |
| HTTP-операция | `toPorts.rules.http` | `rules.to.operation` и `rules.when` |
| Способ сопоставления пути | Регулярное выражение | Точное совпадение, шаблоны, URI templates |
| Проверка заголовков | `headers`, `headerMatches` | `when` с `request.headers[...]` |
| Ограничение исходящих вызовов Pod | `egress` и `toEndpoints` | В приведённом sidecar-варианте проверка выполняется на принимающей стороне |
| Явный запрет HTTP-операции | Список разрешённых L7-операций | Действие `DENY` |
| Проверка JWT и claims | В приложении в рассматриваемой схеме | `RequestAuthentication` вместе с `AuthorizationPolicy` |
| DNS L7 | `rules.dns` | В HTTP AuthorizationPolicy соответствующий механизм отсутствует |

Описание полей приведено в документации. [Cilium L7](https://docs.cilium.io/en/stable/security/policy/layer7/) · [Istio AuthorizationPolicy](https://istio.io/latest/docs/reference/config/security/authorization-policy/) · [Условия Istio](https://istio.io/latest/docs/reference/config/security/conditions/)

## Общие обозначения

| Объект | Значение |
| --- | --- |
| Источник | Pod приложения `checkout` в namespace `clients` |
| ServiceAccount источника | `checkout-sa` |
| Получатель | Pod с меткой `app: orders` в namespace `shop` |
| HTTP-порт получателя | TCP `8080` |
| Service получателя | `orders.shop.svc.cluster.local`, порт 80 → targetPort 8080 |
| Trust domain Istio | `cluster.local` |

Namespace, приложения, Service и ServiceAccount должны существовать. ServiceAccount задаётся в `spec.serviceAccountName` Pod или `spec.template.spec.serviceAccountName` Deployment. Метка `app: orders` должна присутствовать у Pod, для Deployment она задаётся в `spec.template.metadata.labels`.

В Cilium служебная метка `io.cilium.k8s.policy.serviceaccount` выбирает Pod по назначенному ServiceAccount. В Istio `principals` проверяет идентичность из сертификата mTLS вида `cluster.local/ns/clients/sa/checkout-sa`. Если ServiceAccount используют несколько Pod, разрешение распространяется на них. [ServiceAccount в Cilium](https://docs.cilium.io/en/stable/security/policy/kubernetes/#serviceaccounts) · [Источник в Istio](https://istio.io/latest/docs/reference/config/security/authorization-policy/#Source)

Примеры 1–5 являются альтернативами. Для проверки одного варианта следует учитывать остальные разрешающие политики. Базовый `PeerAuthentication` из примера 1 нужен также для примеров 2–6 на стороне Istio.

## 1. Разрешить один метод и один путь от заданного источника

Требуется разрешить `checkout-sa` из `clients` только `POST /v1/orders` к `orders` на TCP 8080.

### Cilium

`endpointSelector` задаёт получателя, `fromEndpoints` — источник. Namespace `shop` берётся из самой политики.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-single-operation
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
```

### Istio

`selector` задаёт получателя, `principals` — источник. Первый ресурс включает обязательный входящий mTLS для `orders`, второй разрешает HTTP-операцию.

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: orders-strict-mtls
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  mtls:
    mode: STRICT
---
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-single-operation
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["POST"]
            paths: ["/v1/orders"]
```

В обеих конфигурациях `DELETE /v1/orders`, другой путь и другой источник не разрешаются этими правилами. Cilium-пример проверяет HTTP без TLS между приложениями. Istio-пример проверяет HTTP, защищённый mTLS между sidecar.

## 2. Разным источникам разрешить разные операции

`checkout-sa` из `clients` может создавать заказы. `billing-sa` из namespace `accounting` может читать список заказов методами GET и HEAD.

### Cilium

Каждый источник связан со своим набором HTTP-операций в отдельном ingress-элементе.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-per-caller
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": accounting
            "io.cilium.k8s.policy.serviceaccount": billing-sa
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^(GET|HEAD)$'
                path: '^/v1/orders$'
```

### Istio

Связь источника и операции задаётся отдельным элементом `rules`.

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-per-caller
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["POST"]
            paths: ["/v1/orders"]
    - from:
        - source:
            principals:
              - cluster.local/ns/accounting/sa/billing-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["GET", "HEAD"]
            paths: ["/v1/orders"]
```

Объединение обоих источников и всех методов в одном элементе разрешило бы каждому источнику все перечисленные операции.

## 3. Проверить Host и точные значения заголовков

Для `POST /v1/orders` дополнительно требуются Host `orders.shop.svc.cluster.local`, `X-API-Version: v1` и `Content-Type: application/json`. Клиент вызывает Service на порту 80, поэтому в Host этого примера нет порта.

### Cilium

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-host-headers
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
                host: '^orders[.]shop[.]svc[.]cluster[.]local$'
                headerMatches:
                  - name: X-API-Version
                    value: v1
                  - name: Content-Type
                    value: application/json
```

### Istio

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-host-headers
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["POST"]
            paths: ["/v1/orders"]
            hosts: ["orders.shop.svc.cluster.local"]
      when:
        - key: request.headers[x-api-version]
          values: ["v1"]
        - key: request.headers[content-type]
          values: ["application/json"]
```

Все условия действуют совместно. Значение `application/json; charset=utf-8` отличается от указанного точного значения. Host и заголовки формирует клиент, а сетевой источник проверяется отдельным селектором или principal. [HTTP-условия Istio](https://istio.io/latest/docs/reference/config/security/conditions/)

## 4. Разрешить GET и HEAD для группы путей

Разрешены пути, начинающиеся с `/v1/orders/`, включая `/v1/orders/123`. Путь `/v1/orders` без завершающего слеша в эту группу не входит.

### Cilium

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-path-prefix
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^(GET|HEAD)$'
                path: '^/v1/orders/.*$'
```

### Istio

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-path-prefix
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["GET", "HEAD"]
            paths: ["/v1/orders/*"]
```

В Cilium используется regex, в Istio здесь используется сопоставление по префиксу. Регулярное выражение Cilium нельзя напрямую переносить в `paths` Istio. Для URL с query string, кодированными символами и повторными слешами нужно отдельно проверить поведение фильтра и приложения. [Сопоставление правил Istio](https://istio.io/latest/docs/reference/config/security/authorization-policy/#Rule)

## 5. Разрешить конкретный gRPC-метод

Разрешён только `/orders.v1.OrderService/GetOrder` на порту 50051. Приложения используют gRPC поверх HTTP/2. В Istio межподовое шифрование обеспечивает sidecar.

### Cilium

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-grpc-operation
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            "io.cilium.k8s.policy.serviceaccount": checkout-sa
      toPorts:
        - ports:
            - port: "50051"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/orders[.]v1[.]OrderService/GetOrder$'
```

### Istio

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-grpc-operation
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["50051"]
            methods: ["POST"]
            paths: ["/orders.v1.OrderService/GetOrder"]
```

Ограничение действует на вызов gRPC-метода. Проверку полей protobuf-сообщения выполняет сервис. Для gRPC HTTP-методом является POST. [Операции Istio](https://istio.io/latest/docs/reference/config/security/authorization-policy/#Operation)

## 6. Ограничить исходящие обращения клиента

Требуется контролировать, куда `checkout` отправляет запросы. Здесь у конфигураций различается область действия.

### Cilium

Egress-политика в `clients` выбирает источник через `endpointSelector`, получателя через `toEndpoints`. Разрешены только `POST /v1/orders` к выбранным Pod и DNS для полного имени Service.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-outbound-orders
  namespace: clients
spec:
  endpointSelector:
    matchLabels:
      "io.cilium.k8s.policy.serviceaccount": checkout-sa
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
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
          rules:
            dns:
              - matchName: orders.shop.svc.cluster.local
```

### Istio

Соответствующее разрешение на `orders` задаётся так.

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-inbound-from-checkout
  namespace: shop
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
    - from:
        - source:
            principals:
              - cluster.local/ns/clients/sa/checkout-sa
      to:
        - operation:
            ports: ["8080"]
            methods: ["POST"]
            paths: ["/v1/orders"]
```

Этот `AuthorizationPolicy` защищает вход в `orders`. Исходящие обращения `checkout` к другим получателям он не ограничивает. Для контроля исходящей сетевой доступности клиента в такой схеме используется, например, egress-политика Cilium. Установка `AuthorizationPolicy` с `selector: app=checkout` проверяла бы входящие обращения к `checkout`. [Назначение selector в Istio](https://istio.io/latest/docs/reference/config/security/authorization-policy/#AuthorizationPolicy)

## Что учитывать при выборе и проверке

**Cilium** позволяет связать источники, назначения, порты и HTTP-операции в сетевой политике и применять её к ingress и egress. В принятой схеме со сквозным TLS между приложениями содержимое HTTP проверяет приложение. Подробные параметры Cilium приведены в [отдельном документе](cilium-l7-networkpolicy.md).

**Istio в sidecar-режиме** подходит для сочетания mTLS между Pod и HTTP-авторизации по удостоверенной идентичности сервиса. `AuthorizationPolicy` применяется к принимающему workload. Дополнительно доступны DENY, JWT-условия и внешняя авторизация. Для JWT нужна настроенная проверка токенов, для внешней авторизации — соответствующий провайдер. [HTTP-авторизация Istio](https://istio.io/latest/docs/tasks/security/authorization/authz-http/)

Наличие ALLOW-политики Istio для выбранного workload ограничивает доступ совпадающими разрешениями. При нескольких ALLOW-политиках достаточно совпадения с одной, действующий DENY имеет приоритет. В Cilium широкое разрешение L4 на тот же поток может сделать узкие L7-правила неэффективными. Оба варианта требуют проверки всех действующих политик.

Манифесты предполагают обычные Pod под управлением Cilium и, для Istio, включение обоих приложений в mesh с корректным перехватом трафика. HTTP-порты должны распознаваться Istio как HTTP, а порт gRPC — как gRPC/HTTP2. Для Service это задаётся подходящим именем порта или `appProtocol`. Метки DNS Pod, домен кластера, trust domain и реальные порты необходимо сверить с установкой.

После выбора пары примеров в тестовой среде проверяют разрешённый вызов, другой источник, другой метод, другой путь, порт и требуемые заголовки. Для Istio дополнительно проверяют фактический mTLS и отказ без него. Для примера 6 отдельно проверяют обращение клиента к другому сервису, чтобы увидеть различие области действия политик. Синтаксическая проверка YAML должна дополняться проверкой принятия ресурсов Cilium/Istio и реального трафика.
