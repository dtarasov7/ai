Настройки придется дополнить: для hotfix требуется завести отдельный прокси-репозиторий в Sonatype Nexus (или скорректировать путь к корню) и добавить новые строки в конфигурацию apt. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
В официальных зеркалах Astra Linux папка hotfix-repository лежит параллельно основному репозиторию (repository-main / repository-extended), а не внутри него. Из-за этого старый прокси в Nexus, который смотрит строго в папку основного релиза, не увидит пакеты хотфиксов. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
Ниже приведена точная схема изменений для обеих систем на примере Astra Linux 1.8.

1. Изменения в Sonatype Nexus (режим Proxy)

У вас есть два варианта настройки Nexus в зависимости от того, как у вас организовано хранение и политика кеширования.

Вариант А: Создать отдельный apt (proxy) репозиторий (рекомендуемый)

Этот способ позволяет выставить для хотфиксов более короткий период жизни метаданных в кеше (Maximum Metadata Age), чтобы срочные патчи появлялись в локальной сети быстрее.
• Для работы через зафиксированный релиз (frozen). В поле Remote storage укажите URL папки конкретного релиза:
https://dl.astralinux.ru/astra/frozen/1.8_x86-64/1.8.5/hotfix-repository/ (подставьте ваш текущий номер обновления вместо 1.8.5). [1] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=489521804), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
• Для работы через плавающий указатель (stable). В поле Remote storage укажите URL ветки stable:
https://dl.astralinux.ru/astra/stable/1.8_x86-64/hotfix-repository/. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
• Distribution. Укажите коды дистрибутивов в настройках репозитория Nexus: 1.8_x86-64-hotfix-main (и 1.8_x86-64-hotfix-extended, если используете расширенный репозиторий). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
• Групповой репозиторий (apt (group)). Если на клиентах вы используете единый групповой репозиторий Nexus, просто добавьте новый прокси-репозиторий hotfix в состав этой группы.

Вариант Б: Поднять точку монтирования на уровень выше

Если ваш текущий прокси-репозиторий в Nexus смотрит, например, на .../frozen/1.8_x86-64/1.8.5/repository-main/, вы можете поменять его URL на уровень выше — .../frozen/1.8_x86-64/1.8.5/. Тогда через один прокси станут доступны и папки repository-*, и hotfix-repository. Минус этого подхода — при обновлении с 1.8.5 на 1.8.6 придется менять путь в Nexus. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)

2. Изменения в настройках apt на серверах Astra Linux

В актуальных версиях Astra Linux 1.8 для хотфиксов предусмотрен отдельный конфигурационный файл /etc/apt/sources.list.d/astra-hotfix.list (вы также можете прописать их в основной /etc/apt/sources.list). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
Важное правило из документации Astra Linux: если на сервере установлено хотя бы одно приложение из расширенного репозитория (extended), подключать нужно оба hotfix-репозитория (и main, и extended), иначе возникнут конфликты зависимостей. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)

Если в Nexus создан отдельный прокси-репозиторий (Вариант А)

Замените адрес в файле /etc/apt/sources.list.d/astra-hotfix.list на ссылку вашего Nexus: [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
text
# Основной и расширенный hotfix-репозитории для Nexus (Вариант А / Вариант Б)
deb https://example.com 1.8_x86-64-hotfix-main main contrib non-free non-free-firmware
deb https://example.com 1.8_x86-64-hotfix-extended main contrib non-free non-free-firmware
Используйте код с осторожностью.
(При использовании общего группового репозитория apt group или прямого пути к корню релиза с папкой hotfix-repository/, аналогичные записи прописываются с соответствующим URL вашего Nexus). [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)

3. Особенности установки и кеширования

• Сброс кеша метаданных в Nexus. По умолчанию устаревание метаданных (Maximum Metadata Age) составляет 24 часа. При выходе новых патчей в hotfix-repository может потребоваться ручной сброс кеша через кнопку Invalidate cache в панели Nexus.
• Обновление пакетов. После настройки списков и выполнения apt update система применит новые версии автоматически, так как индексы сборки в хотфиксах выше базовых. Для установки рекомендуется использовать sudo astra-update -A -r -T. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)
Уточните, пожалуйста:
• Какая ветка Astra Linux у вас используется (1.7 или 1.8)?
• Настроен ли у вас Nexus в режиме Proxy (с выходом в интернет) или Hosted (закрытый контур с ручной загрузкой пакетов)?
Я смогу дать точные пути и настройки под вашу конфигурацию.
