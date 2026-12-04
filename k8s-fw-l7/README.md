dkp-crd.json - это выгрузка CRD из Deckhouse CE 1.73.  ТАм можно посмотреть структуру и назначение полей cilium и istio манифестов

распакуйте dkp-crd.json.gz.b64
cat dkp-crd.json.gz.b64 | base64 -d | gzip -d | dpk-crd.json

Просмотр
crd-wizard.py --crds-file dpk-crd.json