# L7 NetworkPolicy в Cilium — параметры и примеры

Документ подготовлен для внутрикластерного трафика Pod по документации Cilium 1.20.5. Версия установленного Cilium неизвестна. Доступность полей следует сверить с CRD кластера. Примеры используют namespace `shop`, приложения `checkout` и `orders`, домен кластера `cluster.local`.

HTTP-примеры предполагают HTTP без TLS между приложениями. При TLS, который устанавливают и завершают сами приложения в Pod, HTTP-методы, пути и заголовки зашифрованы и недоступны для этих правил.

## 1. Какие возможности охвачены

В Cilium 1.20.5 объект `rules` содержит `http` или `dns`. Для HTTP доступны `method`, `path`, `host`, `headers`, `headerMatches`. Для DNS доступны `matchName` и `matchPattern`. Правила задаются через `CiliumNetworkPolicy` или `CiliumClusterwideNetworkPolicy`. [L7-политики Cilium](https://docs.cilium.io/en/stable/security/policy/layer7/)

| Поле | Что задаёт |
| --- | --- |
| `spec.endpointSelector` | Pod, к которым применяется политика |
| `spec.ingress[].fromEndpoints` | Разрешённые источники |
| `spec.egress[].toEndpoints` | Разрешённые назначения |
| `toPorts[].ports[].port` | Порт приложения, строка |
| `toPorts[].ports[].endPort` | Конец диапазона портов, число |
| `toPorts[].ports[].protocol` | Для HTTP — `TCP`, для обычного DNS — `UDP` и `TCP` |
| `toPorts[].rules.http` | Список разрешённых HTTP-запросов |
| `toPorts[].rules.dns` | Список разрешённых DNS-имён |

Порт проверяется после преобразования порта Service в порт назначения. Если Service использует `port: 80` и `targetPort: 8080`, для показанных политик указывается `8080`. Для HTTP поддерживаются диапазоны портов и именованные порты. Для DNS диапазоны не поддерживаются. [Порты в Cilium](https://docs.cilium.io/en/stable/security/policy/layer4/)

Каждый следующий пример — самостоятельный вариант. Если применить несколько разрешающих политик к одним Pod, доступ будет складываться. Для сравнения вариантов их следует проверять по отдельности.

### 1.1. Источник и получатель в ingress и egress

Источник HTTP-запроса — Pod клиента, который устанавливает соединение и отправляет запрос. Получатель — Pod сервера, который принимает запрос на порту приложения. Для вызова `checkout → orders` источник всегда `checkout`, получатель всегда `orders`.

| Направление правила | Где действует правило | Как задаётся источник | Как задаётся получатель |
| --- | --- | --- | --- |
| `ingress` | На принимающем Pod | `ingress[].fromEndpoints` | `spec.endpointSelector` |
| `egress` | На отправляющем Pod | `spec.endpointSelector` | `egress[].toEndpoints` |

`endpointSelector` выбирает Pod, для которого проверяется политика. Его роль в запросе зависит от направления. `toPorts` в обоих направлениях задаёт порт получателя. Временный исходящий порт клиента в этих примерах не задаётся. [Источники и назначения в правилах Cilium](https://docs.cilium.io/en/stable/security/policy/layer3/#endpoints-based)

### 1.2. Откуда берутся метки для выбора Pod

Для следующего примера используются существующие приложения с такими свойствами.

| Свойство | Источник | Получатель |
| --- | --- | --- |
| Namespace | `clients` | `shop` |
| Метка Pod `app` | `checkout` | `orders` |
| Метка Pod `environment` | `production` | `production` |
| Порт приложения | Исходящее соединение | TCP `8080` |
| ServiceAccount для примера 1.5 | `checkout-sa` | `orders-sa` |

У Deployment метки Pod задаются в `spec.template.metadata.labels`. Метки в `metadata.labels` самого Deployment описывают объект Deployment. Для выбора его Pod нужно использовать метки шаблона Pod. Поле `metadata.name` Deployment или Service автоматически не создаёт метку `app`. [Шаблон Pod в Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#pod-template)

Указанные namespace и приложения должны существовать. Для примеров 1.3–1.4 достаточно меток и доступного HTTP-сервера. Для примера 1.5 дополнительно нужны ServiceAccount и соответствующие `spec.serviceAccountName` у Pod, либо `spec.template.spec.serviceAccountName` у Deployment.

### 1.3. Ingress — получатель в endpointSelector, источник в fromEndpoints

Разрешаем `POST /v1/orders` от `checkout` в namespace `clients` к `orders` в namespace `shop`. Политика создаётся в `shop`, где работает получатель.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-ingress-from-clients
  namespace: shop
spec:
  # Получатель запроса, Pod в namespace shop.
  endpointSelector:
    matchLabels:
      app: orders
      environment: production
  ingress:
    # Источник запроса, Pod в namespace clients.
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
            app: checkout
            environment: production
      toPorts:
        - ports:
            # Порт HTTP-сервера orders.
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
```

Для совпадения получатель должен иметь обе метки из `endpointSelector`. Источник должен одновременно находиться в `clients` и иметь обе указанные метки Pod. Namespace источника Cilium определяет через служебную метку `k8s:io.kubernetes.pod.namespace`.

`metadata.namespace` ограничивает область `endpointSelector` у `CiliumNetworkPolicy`. Выбирать в нём другой namespace нельзя. Для межпространственного вызова namespace удалённой стороны указывается в `fromEndpoints` или `toEndpoints`. При выборе только по меткам Pod без явного namespace такие селекторы ограничиваются namespace политики. В примерах namespace удалённой стороны указан явно. [Namespace в политиках Cilium](https://docs.cilium.io/en/stable/security/policy/kubernetes/#specifying-namespace-in-endpointselector-fromendpoints-toendpoints)

### 1.4. Egress — источник в endpointSelector, получатель в toEndpoints

Тот же вызов ограничивается со стороны `checkout`. Теперь политика создаётся в namespace `clients`. В неё включено разрешение DNS для полного имени `orders.shop.svc.cluster.local`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-egress-to-shop
  namespace: clients
spec:
  # Источник запроса, Pod в namespace clients.
  endpointSelector:
    matchLabels:
      app: checkout
      environment: production
  egress:
    # Получатель запроса, Pod в namespace shop.
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: orders
            environment: production
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
    # Отдельное разрешение запросов к кластерному DNS.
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

Примеры 1.3 и 1.4 можно использовать совместно. Тогда запрос должен пройти исходящую проверку `checkout` и входящую проверку `orders`. Разрешение только на одной стороне не преодолевает запрет на другой. Для HTTP-ответа в рамках разрешённого соединения зеркальное разрешение нового соединения не требуется.

Вызов может идти на Service, например `http://orders.shop.svc.cluster.local/v1/orders`, при `Service.port: 80` и `targetPort: 8080`. `toEndpoints` выбирает Pod за Service по их меткам. Значение `rules.http[].host`, рассмотренное далее, дополнительно проверяет HTTP Host и само по себе не выбирает получателя по сетевой идентичности.

### 1.5. Выбор источника и получателя по ServiceAccount

Следующий ingress-вариант выбирает Pod `orders` с ServiceAccount `orders-sa` и допускает Pod `checkout` с ServiceAccount `checkout-sa` из `clients`. Метки приложения и ServiceAccount проверяются вместе.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-ingress-by-serviceaccount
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
            app: checkout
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

Метка `io.cilium.k8s.policy.serviceaccount` формируется Cilium из ServiceAccount Pod. ServiceAccount с одинаковым именем в разных namespace различаются, поэтому в источнике задан и namespace. Такой выбор использует Kubernetes-идентичность Pod, шифрование TLS настраивается отдельно. Аналогичный селектор можно использовать в `toEndpoints` для egress. [ServiceAccount в политиках Cilium](https://docs.cilium.io/en/stable/security/policy/kubernetes/#serviceaccounts)

### 1.6. Как расширять селекторы и проверять результат

Для одной стороны запроса действуют следующие правила.

- Все пары в одном `matchLabels` должны совпасть одновременно.
- `matchLabels` и `matchExpressions` одного селектора действуют совместно. Например, `operator: In` с `values: [checkout, billing]` выбирает одно из двух значений метки `app`. Полный пример приведён в разделе 5.1.
- Несколько элементов `fromEndpoints` или `toEndpoints` разрешают альтернативные группы Pod. Разнесение namespace и метки приложения по двум элементам создаст две разрешённые группы. Для выбора приложения в конкретном namespace их помещают в один элемент.
- `endpointSelector: {}` у `CiliumNetworkPolicy` выбирает все Pod namespace политики. Для `CiliumClusterwideNetworkPolicy` область выбора охватывает кластер и может быть ограничена namespace, как в разделе 7.2.

Сначала проверяют реальные метки и ServiceAccount Pod.

```bash
kubectl -n clients get pods -l app=checkout,environment=production --show-labels
kubectl -n shop get pods -l app=orders,environment=production --show-labels
kubectl -n clients get pods -l app=checkout -o custom-columns=NAME:.metadata.name,SERVICEACCOUNT:.spec.serviceAccountName
kubectl -n shop get pods -l app=orders -o custom-columns=NAME:.metadata.name,SERVICEACCOUNT:.spec.serviceAccountName
kubectl -n shop get service orders -o yaml
```

Для совместных примеров 1.3–1.4 ожидается следующая проверка на выбранных Pod. Учитываются также остальные политики кластера.

| Запрос | Ожидаемый результат |
| --- | --- |
| `checkout`, `clients`, `environment=production` → `orders`, `shop`, `environment=production`, `POST /v1/orders`, TCP 8080 | Разрешён приведёнными правилами |
| Другой источник → тот же выбранный `orders` | Ingress-правило не разрешает вызов |
| Выбранный `checkout` → другой получатель | Egress-правило не разрешает HTTP-вызов |
| Те же выбранные Pod, `DELETE /v1/orders` | HTTP-правило не разрешает запрос |
| Те же выбранные Pod, другой порт приложения | Правило порта не разрешает соединение |

Pod, который не совпал с `endpointSelector`, находится за пределами действия конкретной политики. Его доступ определяется остальными политиками и режимом enforcement.

## 2. HTTP-параметры

| Параметр внутри `rules.http[]` | Назначение | Пример |
| --- | --- | --- |
| `method` | Регулярное выражение для метода | `'^(GET\|HEAD)$'` |
| `path` | Регулярное выражение для пути | `'^/v1/orders/[0-9]+$'` |
| `host` | Регулярное выражение для HTTP Host | `'^orders[.]shop[.]svc[.]cluster[.]local(:8080)?$'` |
| `headers` | Наличие заголовка или заголовок с заданным значением | `'X-Request-ID'`, `'X-API-Version: v1'` |
| `headerMatches` | Структурированная проверка заголовков | `name`, `value`, `secret`, `mismatch` |

Пропущенные `method`, `path` и `host` не ограничивают соответствующую часть запроса. Для точных совпадений в примерах используются `^` и `$`. Документация описывает выражения как extended POSIX regex. Значения `headerMatches.value` сравниваются точно. [HTTP-поля Cilium](https://docs.cilium.io/en/stable/security/policy/layer7/#http) · [API PortRuleHTTP](https://pkg.go.dev/github.com/cilium/cilium@v1.20.5/pkg/policy/api#PortRuleHTTP)

### 2.1. Один метод и один путь, ingress

Разрешает `checkout` вызывать у `orders` только `POST /v1/orders`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-create-only
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
```

### 2.2. Несколько методов, пути с идентификатором и Host

Разрешает чтение числового идентификатора заказа и создание заказа. Все условия одного элемента `http` должны выполниться вместе. Элементы списка `http` образуют альтернативы.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-http-routes
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^(GET|HEAD)$'
                path: '^/v1/orders/[0-9]+$'
                host: '^orders[.]shop[.]svc[.]cluster[.]local(:8080)?$'
              - method: '^POST$'
                path: '^/v1/orders$'
                host: '^orders[.]shop[.]svc[.]cluster[.]local(:8080)?$'
```

`host` проверяет заголовок запроса. Клиент должен использовать указанное имя. При обращении по короткому имени Service или по IP значение Host будет другим.

### 2.3. Проверка заголовков

Для создания заказа требуются `X-Request-ID`, версия API и точное значение `Content-Type`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-required-headers
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
                headers:
                  - 'X-Request-ID'
                  - 'X-API-Version: v1'
                headerMatches:
                  - name: Content-Type
                    value: application/json
```

Значение `application/json; charset=utf-8` отличается от `application/json`. Проверка наличия заголовка не проверяет достоверность его содержимого.

## 3. Расширенные параметры headerMatches

| Поле | Значение |
| --- | --- |
| `name` | Обязательное имя заголовка |
| `value` | Ожидаемое точное значение |
| `secret.name` | Имя Secret со значением |
| `secret.namespace` | Namespace Secret |
| `mismatch` | Действие при несовпадении |

При отсутствии `value` и `secret` достаточно наличия заголовка. Secret должен содержать ровно одну запись. При заданных `secret` и `value` значение `value` используется как резервное, если Secret не найден. [API HeaderMatch](https://pkg.go.dev/github.com/cilium/cilium@v1.20.5/pkg/policy/api#HeaderMatch)

### 3.1. Сравнение со значением из Secret

Значение в примере демонстрационное. Для работы Cilium должен иметь настроенный доступ к Secret и поддержку доставки его значения в механизм L7-политик.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: orders-header-value
  namespace: shop
type: Opaque
stringData:
  value: example-client-value
---
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-header-from-secret
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
                headerMatches:
                  - name: X-Client-Value
                    secret:
                      name: orders-header-value
                      namespace: shop
```

Этот вариант хранит ожидаемое значение в Secret. Сам HTTP-заголовок передаётся по HTTP, согласно условиям примера.

### 3.2. Все варианты mismatch

| `mismatch` | При несовпадении заголовка |
| --- | --- |
| Поле отсутствует | Этот HTTP-элемент не разрешает запрос |
| `LOG` | Несовпадение регистрируется, проверка остальных условий продолжается |
| `ADD` | Ожидаемое значение добавляется к заголовку |
| `DELETE` | Несовпавший заголовок удаляется целиком |
| `REPLACE` | Заголовок заменяется ожидаемым значением или добавляется при отсутствии |

Непустой `mismatch` позволяет обработать несовпадение без отклонения запроса этим условием. Остальные условия правила продолжают действовать. [Действия MismatchAction](https://pkg.go.dev/github.com/cilium/cilium@v1.20.5/pkg/policy/api#MismatchAction)

Следующий пример одновременно показывает строгую проверку и четыре действия. `X-API-Version` обязателен с точным значением, остальные заголовки при несовпадении обрабатываются указанным способом.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-header-actions
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
                headerMatches:
                  - name: X-API-Version
                    value: v1
                  - name: X-Client-Revision
                    value: v2
                    mismatch: LOG
                  - name: X-Feature
                    value: orders
                    mismatch: ADD
                  - name: X-Debug
                    value: disabled
                    mismatch: DELETE
                  - name: X-Environment
                    value: production
                    mismatch: REPLACE
```

## 4. Egress — ограничения со стороны вызывающего Pod

Выбирается `checkout`. Разрешён исходящий HTTP к `orders` с указанными операциями и DNS к кластерному резолверу. Метки DNS Pod и домен кластера необходимо сверить с установкой.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-egress-orders
  namespace: shop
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
            - port: "8080"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/v1/orders$'
              - method: '^GET$'
                path: '^/v1/orders/[0-9]+$'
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

Для разрешения коротких имён нужно учитывать полные DNS-запросы, сформированные с search suffix. Пример гарантирует разрешение указанного полного имени. При NodeLocal DNSCache путь и селекторы DNS требуют отдельной проверки.

## 5. Выбор источников и портов

### 5.1. Источники из другого namespace и matchExpressions

Пример допускает Pod `checkout` или `billing` из namespace `clients`. Используется именованный порт `http`, объявленный у принимающего Pod, например `containers[].ports[].name: http` при `containerPort: 8080`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-cross-namespace
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": clients
          matchExpressions:
            - key: app
              operator: In
              values:
                - checkout
                - billing
      toPorts:
        - ports:
            - port: http
              protocol: TCP
          rules:
            http:
              - method: '^GET$'
                path: '^/v1/orders/[0-9]+$'
```

`endpointSelector` в namespaced-политике выбирает Pod её namespace. Источники здесь явно ограничены другим namespace и метками. [Выбор endpoints](https://docs.cilium.io/en/stable/security/policy/layer3/)

### 5.2. Несколько портов и диапазон

На портах 8080 и 8081 разрешены GET-запросы к `/healthz` и `/readyz`. На диапазоне 9000–9002 разрешён только `GET /metrics`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-multiple-ports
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
            - port: "8080"
              protocol: TCP
            - port: "8081"
              protocol: TCP
          rules:
            http:
              - method: '^GET$'
                path: '^/(healthz|readyz)$'
        - ports:
            - port: "9000"
              endPort: 9002
              protocol: TCP
          rules:
            http:
              - method: '^GET$'
                path: '^/metrics$'
```

Доступность `endPort` с L7 проверяется по установленной версии Cilium. [Диапазоны портов](https://docs.cilium.io/en/stable/security/policy/layer4/#example-port-ranges)

## 6. gRPC через HTTP/2

Для незашифрованного gRPC можно ограничить HTTP-метод `POST` и путь вида `/package.Service/Method`. Пример разрешает только метод `GetOrder`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: orders-grpc-method
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: orders
  ingress:
    - fromEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": shop
            app: checkout
      toPorts:
        - ports:
            - port: "50051"
              protocol: TCP
          rules:
            http:
              - method: '^POST$'
                path: '^/orders[.]v1[.]OrderService/GetOrder$'
```

Проверяются HTTP-атрибуты вызова. Поля protobuf-сообщения должны проверяться сервисом. Путь метода задаётся gRPC поверх HTTP/2. [Спецификация gRPC HTTP/2](https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md)

## 7. DNS — все варианты параметров

| Поле | Поведение |
| --- | --- |
| `matchName` | Разрешает конкретное имя |
| `matchPattern` | Разрешает имена по шаблону со звёздочкой |
| `matchPattern: "*"` | Разрешает любые DNS-имена |

Звёздочка внутри шаблона не пересекает точку. Поэтому `*.shop.svc.cluster.local` охватывает Service в namespace `shop`, а `*.*.svc.cluster.local` — Service в разных namespace. Тип запроса A, AAAA, TXT и другие этим правилом не ограничивается. [DNS-политики](https://docs.cilium.io/en/stable/security/policy/layer7/#dns-policy-and-ip-discovery)

### 7.1. Точное имя, шаблон namespace и частичный шаблон

В этом примере разрешены DNS-запросы к одному Service в namespace `shared`, всем Service в `shop` и Service с именем `report-*` в `analytics`. DNS доступен по UDP и TCP.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: checkout-dns-patterns
  namespace: shop
spec:
  endpointSelector:
    matchLabels:
      app: checkout
  egress:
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
              - matchName: catalog.shared.svc.cluster.local
              - matchPattern: '*.shop.svc.cluster.local'
              - matchPattern: 'report-*.analytics.svc.cluster.local'
```

Политика разрешает DNS-запросы. Соединения к найденным сервисам необходимо разрешить отдельными egress-правилами, например как в разделе 4.

### 7.2. Любые DNS-имена без включения default deny этим правилом

Для общего правила разрешения DNS используется `CiliumClusterwideNetworkPolicy`. Здесь область применения ограничена Pod приложения `checkout` в `shop`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: checkout-dns-all-names
spec:
  endpointSelector:
    matchLabels:
      "k8s:io.kubernetes.pod.namespace": shop
      app: checkout
  enableDefaultDeny:
    ingress: false
    egress: false
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s:k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: ANY
          rules:
            dns:
              - matchPattern: '*'
```

`enableDefaultDeny.egress: false` позволяет этой политике не включать общий default deny исходящего направления. Другие политики могут включить его. Для L7 ограничивающие правила продолжают действовать даже при `enableDefaultDeny: false`, поэтому здесь явно разрешены все DNS-имена. [Режимы enforcement](https://docs.cilium.io/en/stable/security/policy/intro/)

## 8. Сочетание правил и ограничения

- Условия внутри одного HTTP-элемента соединяются логическим И, элементы списка HTTP — логическим ИЛИ.
- Списки разрешений разных политик объединяются. Широкое разрешение на тот же источник и TCP-порт без L7 может открыть все HTTP-запросы.
- HTTP и DNS задаются в отдельных `toPorts`. Для пересекающихся endpoints на одном порту нельзя смешивать разные L7-типы.
- `http: [{}]` разрешает любой HTTP-запрос на выбранном потоке. Пропущенный `rules` даёт разрешение L4 без проверки HTTP.
- HTTP-отказ обычно возвращается как 403, DNS-отказ — как REFUSED. Тест должен проверять и соединение, и прикладной ответ. [Поведение L7-политик](https://docs.cilium.io/en/stable/security/policy/layer7/)
- В режиме enforcement `default` ingress/egress-политика обычно включает default deny для выбранного направления. Необходимые probes, мониторинг и другие соединения добавляются в разрешения. [Режимы enforcement](https://docs.cilium.io/en/stable/security/policy/intro/)
- `ingressDeny` и `egressDeny` поддерживают запреты L3/L4. Для запрещённого HTTP-метода используется список разрешённых HTTP-операций. [API PortDenyRule](https://pkg.go.dev/github.com/cilium/cilium@v1.20.5/pkg/policy/api#PortDenyRule)
- В рассмотренном API отсутствуют поля для проверки JSON-тела, SQL-запроса, JWT-подписи, роли пользователя или HTTP-кода ответа. Это задачи приложения или специализированных средств.
- `toFQDNs` выбирает назначения по IP из DNS-ответов. HTTP Host проверяется отдельным полем `host`. Для Cilium-managed Pod в приведённых примерах используются `toEndpoints`. [Правила L3](https://docs.cilium.io/en/stable/security/policy/layer3/)
- Старые примеры с `rules.kafka`, `rules.l7` и `l7proto` требуют сверки с версией. В API 1.20.5 объект `L7Rules` содержит только HTTP и DNS. [API L7Rules](https://pkg.go.dev/github.com/cilium/cilium@v1.20.5/pkg/policy/api#L7Rules)

## 9. Проверка в целевом кластере

После выбора примера его YAML сохраняют отдельно, например в `selected-policy.yaml`. Имена namespace, метки и порты должны соответствовать приложениям.

```bash
kubectl explain ciliumnetworkpolicy.spec.ingress.toPorts.rules.http --recursive
kubectl explain ciliumnetworkpolicy.spec.egress.toPorts.rules.dns --recursive
kubectl apply --dry-run=server -f selected-policy.yaml
kubectl -n shop get ciliumnetworkpolicy
```

Server-side dry run проверяет ресурс по API кластера. После применения в тестовой среде дополнительно проверяют статус принятия политики Cilium, разрешённый запрос и отказы при другом источнике, методе, пути, Host и заголовке. Для DNS проверяют разрешённое и запрещённое имя по UDP и TCP. Успешная проверка YAML сама по себе не подтверждает фильтрацию трафика.
