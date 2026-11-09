Ваша информация абсолютно точна. В отличие от РЕД ОС (которая работает по модели плавающего обновления, где новые пакеты постоянно подливаются в единый репозиторий), Astra Linux Special Edition строится вокруг строгой сертификации ФСТЭК и Минобороны, поэтому использует модель фиксированных (замороженных) срезов и кумулятивных обновлений. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564)
Для баланса между жесткой сертификацией и необходимостью быстро закрывать уязвимости в Astra Linux выстроена многоуровневая система репозиториев, включающая механизм hotfix. [1] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=489521804), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564)

1. Разделение по назначению (составу пакетов)

В актуальных ветках системы (1.7 и 1.8) пакеты разделены по уровню доверия и сертификации: [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564)
• Основной репозиторий (main). Содержит базовую операционную систему и прикладное ПО, прошедшее полную проверку и сертификацию. В ветке 1.8 сюда же сразу включаются средства разработки. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354), [3] (https://wiki.quarta-embedded.ru/doku.php?id=astra-repository)
• Базовый репозиторий (base). Использовался в ветке 1.7. Включал в себя содержимое main плюс сертифицированные средства разработки и сборки пакетов. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397), [2] (https://wiki.quarta-embedded.ru/doku.php?id=astra-repository), [3] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354)
• Расширенный репозиторий (extended). Содержит дополнительное, стороннее и экспериментальное ПО (например, свежие версии баз данных или веб-серверов). Пакеты здесь не сертифицированы, обновляются чаще, а их работа в режимах жесткого мандатного контроля (ЗПС) не гарантируется. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564)

2. Разделение по способу доставки: frozen против stable

Чтобы удовлетворить требования безопасников и администраторов, интернет-зеркала Astra Linux разделены на два параллельных дерева: [1] (https://docs.astralinux.ru/latest/guide/compound/repo/)
• Зафиксированные репозитории (frozen). Это та самая «замороженная» модель. Под каждое плановое оперативное обновление (например, 1.7.5 или 1.8.6) создается отдельная статичная папка с уникальной ссылкой. Содержимое этой папки никогда не меняется. Это сделано для того, чтобы администратор мог протестировать конкретный срез системы на стенде и гарантированно раскатать точно такие же версии пакетов на боевые серверы без риска, что за ночь в репозиторий прилетит что-то новое. [1] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=263048057), [2] (https://docs.astralinux.ru/latest/guide/compound/repo/), [3] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=302028564), [4] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354)
• Обновляемая ветка (stable). Это динамическая ссылка (симлинк), которая всегда указывает на самое свежее на данный момент кумулятивное обновление (например, внутри ветки 1.8_x86-64). Сделано для удобства автоматизации: если подключить stable, система будет обновляться до новых релизов без ручной правки путей в sources.list, но контроль над «заморозкой» версий теряется. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=537625333), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=149062354), [3] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=263048057), [4] (https://docs.astralinux.ru/latest/guide/compound/repo/)

3. Как устроены обновления и зачем ввели hotfix


Плановые оперативные обновления

Раньше цикл выглядел строго: раз в несколько месяцев выходило кумулятивное оперативное обновление (например, переход с 1.8.5 на 1.8.6). Вся система целиком переезжала на новый фиксированный срез, по которому выпускался официальный Бюллетень безопасности. Ждать такого планового релиза приходилось долго, а ставить пакеты из разных срезов вперемешку строго запрещалось регламентом. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=506891033), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397), [3] (https://docs.astralinux.ru/latest/guide/compound/repo/), [4] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=263048057), [5] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=3276859)

Репозитории hotfix (срочные исправления)

Когда угрозы безопасности потребовали выпускать патчи за считанные дни или часы, в справочном центре Astra Linux закрепили концепцию Hotfix-репозиториев: [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397), [2] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=489521804)
• Назначение. Это отдельный небольшой репозиторий, который подключается поверх текущего планового обновления (например, версия системы приобретает вид 1.8.6.hotfix46 или 1.7.11.hotfix51). Туда попадают только точечные патчи для закрытия критических уязвимостей (CVE) и исправления серьезных сбоев.
• Оперативность без потери сертификации. В отличие от полного кумулятивного обновления, хотфикс собирается и тестируется по ускоренному циклу безопасной разработки, что позволяет разработчикам выкладывать его между большими релизами.
• Сохранение принципа «заморозки». Каждый такой хотфикс тоже имеет свою строгую нумерацию, дату фиксации и выпускается отдельным Бюллетенем безопасности. В дереве frozen для него создается свой неизменяемый каталог, а в дереве stable — обновляемая ссылка на самый актуальный хотфикс для текущего релиза.
• Поглощение плановым обновлением. Хотфиксы не заменяют плановые обновления. Когда выходит следующее большое оперативное обновление (например, 1.8.7), оно автоматически включает в себя все накопленные ранее хотфиксы. [1] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=522847308), [2] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=506891033), [3] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=537625333), [4] (https://wiki.astralinux.ru/plugins/viewsource/viewpagesrc.action?pageId=489521804), [5] (https://docs.astralinux.ru/latest/guide/compound/repo/), [6] (https://wiki.astralinux.ru/pages/viewpage.action?pageId=461742397)

Итоговое сравнение подходов


Параметр	РЕД ОС	Astra Linux Special Edition
Модель репозитория	Единый плавающий (rolling внутри мажорной версии)	Фиксированные кумулятивные срезы (frozen) + динамический указатель (stable)
Срочные патчи	Сразу заливаются в общий поток пакетов	Выносятся в отдельные репозитории hotfix поверх текущего релиза
Обновление системы	Обычный dnf update подтягивает все новое	Специализированная утилита astra-update по инструкции из Бюллетеня безопасности

