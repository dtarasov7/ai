"""Generate Prometheus recording rules from a local Deployment inventory."""

import argparse
import json
import sys
from pathlib import Path

import yaml


def build_rules(config):
    entries = config.get("deployments") if isinstance(config, dict) else None
    if not isinstance(entries, list) or not entries:
        raise ValueError("deployments: ожидается непустой список")

    rules = []
    seen = set()
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) - {"namespace", "name", "minAvailable"}:
            raise ValueError(f"deployments[{index}]: проверьте поля namespace, name, minAvailable")
        ns, name = entry.get("namespace"), entry.get("name")
        if not all(isinstance(s, str) and s and s == s.strip() for s in (ns, name)):
            raise ValueError(f"deployments[{index}]: namespace и name должны быть непустыми строками")
        if (ns, name) in seen:
            raise ValueError(f"Повтор Deployment {ns}/{name}")
        seen.add((ns, name))
        selector = f'{{namespace={json.dumps(ns)},deployment={json.dumps(name)}}}'
        desired = f"max(kube_deployment_spec_replicas{selector})"
        available = f"max(kube_deployment_status_replicas_available{selector})"
        expressions = {
            "present": f"({desired} >= bool 0) or vector(0)",
            "desired": desired,
            "available": f"{available} or vector(0)",
            "below_desired": f"{available} < bool {desired}",
        }
        if "minAvailable" in entry:
            minimum = entry["minAvailable"]
            if type(minimum) is not int or minimum < 0:
                raise ValueError(f"{ns}/{name}: minAvailable должен быть целым числом >= 0")
            expressions["minimum"] = f"vector({minimum})"
            expressions["below_minimum"] = f"{available} < bool {minimum}"
        for suffix, expr in expressions.items():
            rules.append({"record": f"required_deployment_{suffix}", "expr": expr,
                          "labels": {"namespace": ns, "deployment": name}})
    return {"groups": [{"name": "required-deployments", "rules": rules}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--format", choices=["rules", "operator", "deckhouse"], required=True)
    parser.add_argument("--namespace", help="namespace ресурса PrometheusRule")
    args = parser.parse_args()
    if args.namespace and args.format != "operator":
        parser.error("--namespace применяется только с --format operator")
    try:
        spec = build_rules(yaml.safe_load(args.inventory.read_text(encoding="utf-8")))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.exit(1, f"Ошибка: {exc}\n")

    document = spec
    if args.format != "rules":
        metadata = {"name": "required-deployments"}
        if args.format == "operator":
            api, kind = "monitoring.coreos.com/v1", "PrometheusRule"
            metadata["namespace"] = args.namespace or "monitoring"
        else:
            api, kind = "deckhouse.io/v1", "CustomPrometheusRules"
        document = {"apiVersion": api, "kind": kind, "metadata": metadata, "spec": spec}
    yaml.safe_dump(document, sys.stdout, sort_keys=False, allow_unicode=True, width=160)


if __name__ == "__main__":
    main()
