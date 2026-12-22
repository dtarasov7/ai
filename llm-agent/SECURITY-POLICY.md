# Coding Agent security policy

`security_policy` selects which built-in rules are mandatory for specific project-relative paths. `security_guidance` selects the mode. `warn` is the default and reports findings during edits. `enforce` keeps advisory findings and checks configured rules across the entire prepared `/apply` set before confirmation. `off` disables artifact analysis. Command isolation and publication confirmation have separate controls.

The rule IDs and messages live in `SECURITY_RULES` and their detection logic lives in `SECURITY_WORKER` in [coding_agent.py](coding_agent.py). The analyzer runs locally without executing artifacts. The [full rule catalog](SECURITY-POLICY-ru.md#откуда-берутся-правила) describes all eight IDs and links to their technical references. YAML can select an existing rule for enforcement. A new detection condition requires code, a registered ID and tests for a match, a safe case and incomplete input.

Copy the full `coding_agent.yaml` to a trusted location outside the editable project and replace the two settings shown in an example. Start the agent with `python3 coding_agent.py --config /path/to/agent-prod.yaml --workspace /path/to/project`. Restart after changing the policy. Inspect effective settings in `/security` and per-instruction findings in `/security-review`. The current policy applies to saved and resumed edits as well.

Every mandatory rule needs nonempty `paths`, `existing` and `block_draft`. Path globs are case-sensitive and match complete relative paths. `*` can match `/`. Use an exact path to select one file. `existing: block` rejects all matches. `existing: allow` permits an existing match if its semantic location stays the same and its severity does not increase. Publication compares against the original and the draft gate compares against the previous draft. `block_draft: true` also applies the rule when saving the draft.

## Configuration examples

### Warnings only

```yaml
security_guidance: warn
security_policy: {}
```

### Kubernetes. Strict production rules with gradual hostPath cleanup

```yaml
security_guidance: enforce
security_policy:
  k8s_host_pid:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
  k8s_privileged:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
  k8s_host_path:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: allow
    block_draft: false
```

### Python. Keep existing matches and block new matches at publication

```yaml
security_guidance: enforce
security_policy:
  py_subprocess_shell:
    paths: [src/*.py]
    existing: allow
    block_draft: false
  py_pickle_loads:
    paths: [src/*.py]
    existing: allow
    block_draft: false
```

### Ansible. Block draft writes for the tasks of a selected role

```yaml
security_guidance: enforce
security_policy:
  ansible_tls_validation:
    paths: [roles/download/tasks/*.yml, roles/download/tasks/*.yaml]
    existing: block
    block_draft: true
```

### Bash and HTML. Two rules with different scopes

```yaml
security_guidance: enforce
security_policy:
  bash_eval_expansion:
    paths: [scripts/deploy.sh]
    existing: block
    block_draft: false
  js_html_sink:
    paths: [web/*.js, web/*.mjs, web/*.html]
    existing: block
    block_draft: false
```

### Remove the hostPID prohibition and keep the privileged container rule

```yaml
security_guidance: enforce
security_policy:
  k8s_privileged:
    paths: [manifests/prod/*.yaml, manifests/prod/*.yml]
    existing: block
    block_draft: false
```

### Disable all local artifact analysis

```yaml
security_guidance: 'off'
security_policy: {}
```

Remove a rule entry to stop enforcing it. It can still produce advisory warnings. When removing the last mandatory entry, switch to `warn` or `off`. Use `--security-guidance warn` or `--security-guidance off` to override the mode for one run while retaining the configured rules in YAML.

`SECURITY_POLICY_VIOLATION` reports a match. `SECURITY_POLICY_UNVERIFIED` reports a coverage gap, such as an unrendered template in scope. `SECURITY_ANALYZER_ERROR` reports analyzer failure. On `/apply`, all three stop publication before the first write.

Separate full YAML configurations already support different project policies through `--config`. Detection logic remains part of the single-file agent.
