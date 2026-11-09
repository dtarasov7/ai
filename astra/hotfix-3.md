Для Astra Linux Special Edition 1.7 механизм hotfix официально появился начиная с оперативного обновления 1.7.10. Главное отличие от ветки 1.8 — наличие третьего компонента репозитория: base (базовый репозиторий со средствами разработки). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
Ниже приведены точные настройки для Sonatype Nexus и клиентов apt под ветку 1.7.

1. Настройка Sonatype Nexus (apt (proxy))

Создайте новый прокси-репозиторий для хотфиксов (например, astra-1.7-hotfix) со следующими параметрами:
• Remote storage (если используете фиксированный релиз frozen). Укажите URL конкретного релиза начиная с 1.7.10:https://astralinux.ru (подставьте ваш актуальный номер обновления, например 1.7.10 или 1.7.11).
• Remote storage (если используете плавающий указатель stable). Укажите общий путь ветки:https://astralinux.ru.
• Distribution. Укажите используемые коды дистрибутивов в настройках репозитория Nexus:
1.7_x86-64-hotfix-main, 1.7_x86-64-hotfix-base, 1.7_x86-64-hotfix-extended (или stable-hotfix-main, stable-hotfix-base, stable-hotfix-extended для ветки stable). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
• Maximum Metadata Age. Рекомендуется снизить с дефолтных 1440 минут (24 часа) до 60 минут (или меньше), чтобы Nexus оперативно подхватывал свежие патчи безопасности.
(Если вы используете групповой репозиторий apt (group) для выдачи всех пакетов единой ссылкой, добавьте созданный astra-1.7-hotfix в его состав).

2. Настройка apt на серверах Astra Linux 1.7

Создайте отдельный файл /etc/apt/sources.list.d/astra-hotfix.list (или добавьте строки в основной /etc/apt/sources.list), заменив адрес официального зеркала на ссылку вашего Nexus.
Важное требование регламента Astra Linux: если на сервере установлены пакеты из репозитория base или extended, подключать соответствующие hotfix-репозитории нужно обязательно вместе с main, иначе при обновлении возникнут конфликты зависимостей. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)

Вариант для frozen (привязка к конкретному релизу, например 1.7.10):

text
# Основной hotfix-репозиторий
deb https://example.com 1.7_x86-64-hotfix-main main contrib non-free

# Базовый hotfix-репозиторий (если используется base)
deb https://example.com 1.7_x86-64-hotfix-base main contrib non-free

# Расширенный hotfix-репозиторий (если используется extended)
deb https://example.com 1.7_x86-64-hotfix-extended main contrib non-free
Используйте код с осторожностью.
(Обратите внимание: в отличие от Astra 1.8, в ветке 1.7 секция non-free-firmware в строках репозиториев не используется). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=158598882)

Вариант для stable (автоматическое следование за последним релизом):

text
deb https://example.com stable-hotfix-main main contrib non-free
deb https://example.com stable-hotfix-base main contrib non-free
deb https://example.com stable-hotfix-extended main contrib non-free
Используйте код с осторожностью.

3. Нюансы применения в 1.7

• Репозиторий extended может отсутствовать. Для некоторых релизов 1.7 (или конкретных хотфиксов) пакеты в hotfix-extended могут не выпускаться. Если при выполнении sudo apt update вы получите ошибку 404 Not Found на ветку hotfix-extended, просто закомментируйте эту строку в astra-hotfix.list. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
• Установка обновлений. После настройки списков выполните sudo apt update и запустите штатное обновление системы через утилиту sudo astra-update -A -r -T (или sudo apt dist-upgrade, если регламент вашего объекта не требует обязательного использования astra-update).
Уточните, пожалуйста:
• Какое оперативное обновление 1.7 у вас сейчас установлено (например, 1.7.5, 1.7.8 или уже 1.7.10+)?
• Если у вас версия ниже 1.7.10, планируете ли вы переход на актуальный срез для получения поддержки hotfix?
Я подскажу нюансы миграции через Nexus, если потребуется обновление с более раннего релиза 1.7.

