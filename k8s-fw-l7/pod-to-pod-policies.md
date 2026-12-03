# Ограничение запросов между Pod с помощью Cilium и Istio

Рассматривается трафик между Pod внутри одного Kubernetes-кластера. Cilium установлен как CNI. Для примеров используются приложения `checkout` и `orders`.

В вариантах без Istio TLS, если он требуется, устанавливают и завершают сами приложения в Pod. В варианте с Istio используется sidecar-режим, mTLS между Pod обеспечивают sidecar-контейнеры Istio, а приложение обращается к своему sidecar по HTTP.

| Вариант | Шифрование между Pod | Ограничения соединений L3/L4 | Ограничения HTTP-запросов L7 |
| --- | --- | --- | --- |
| Cilium, приложения используют HTTP | TLS отсутствует | Cilium | Cilium через `CiliumNetworkPolicy` |
| Cilium, приложения используют TLS | TLS между приложениями | Cilium | В принимающем приложении |
| Cilium и Istio в sidecar-режиме | mTLS между sidecar Istio | Cilium | Istio через `AuthorizationPolicy` |

## 1. Cilium, HTTP между Pod

Cilium может ограничивать как соединения, так и отдельные HTTP-запросы. Правила L7 задаются в `CiliumNetworkPolicy`, например через `rules.http` с разрешёнными методами и путями.

Для сервиса `orders` можно разрешить обращения только от Pod приложения `checkout`, только на TCP-порт `8080` и только с методом `POST` по пути `/v1/orders`.

Для этого в Cilium должна быть включена поддержка L7. Стандартный ресурс Kubernetes `NetworkPolicy` позволяет задавать ограничения L3/L4. HTTP-методы и пути задаются через ресурсы политик Cilium. [Политики Cilium](https://docs.cilium.io/en/stable/security/policy/index.html)

## 2. Cilium, TLS между приложениями в Pod

Приложение-клиент устанавливает TLS-соединение непосредственно с приложением-сервером. Сертификаты, доверие к ним и обработку TLS обеспечивают приложения.

Cilium ограничивает этот поток на L3/L4, например разрешает Pod приложения `checkout` обращаться к Pod приложения `orders` только на TCP-порт `8443`.

HTTP-метод, путь и заголовки находятся внутри зашифрованного соединения. При такой схеме Cilium не может фильтровать их. Ограничения вида «разрешить `POST /v1/orders`» выполняет принимающее приложение после расшифровки запроса.

## 3. Cilium и Istio, mTLS между sidecar

В каждый участвующий Pod добавляется sidecar Istio. Приложения используют HTTP, а sidecar устанавливают и завершают mTLS-соединения между Pod. Участок между приложением и его sidecar внутри одного Pod использует HTTP. [Обработка TLS в Istio](https://istio.io/latest/docs/ops/configuration/traffic-management/tls-configuration/)

Для обязательного mTLS на принимающей стороне задаётся `PeerAuthentication` с режимом `STRICT`. Клиентская конфигурация Istio должна обеспечивать исходящий mTLS. При стандартной конфигурации взаимодействия внутри mesh это выполняется механизмом auto mTLS. [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/) · [Auto mTLS](https://istio.io/latest/docs/ops/configuration/traffic-management/tls-configuration/)

Правила L7 задаются в `AuthorizationPolicy` принимающего сервиса. Например, сервису `orders` разрешают только запросы `POST /v1/orders` от идентичности Kubernetes ServiceAccount приложения `checkout`. Источник подтверждается через mTLS. Sidecar принимающего Pod проверяет HTTP-запрос после расшифровки. [AuthorizationPolicy](https://istio.io/latest/docs/reference/config/security/authorization-policy/)

Cilium продолжает ограничивать сетевую доступность на L3/L4. Политики должны разрешать необходимые соединения приложений и компонентов Istio.

## Проверка ограничений

Для выбранной схемы проверяют разрешённый вызов и попытку обращения от запрещённого Pod. Для L7 дополнительно проверяют запрещённый HTTP-метод и запрещённый путь. Для Istio с обязательным mTLS проверяют отказ при подключении без mTLS.

При проверке учитывают все действующие разрешающие политики. Дополнительное широкое разрешение может расширить доступ, поэтому наличие отдельного ограничивающего правила следует подтверждать отрицательными тестами.
