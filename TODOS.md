# TODOs

## Pre-commit hook ergänzen

- Wenn rd-test_utils released wurde als Dependency ergänzen bzw aktualisieren.
- Danach den Hook in ".pre-commit-config.yaml" ergänzen

```
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest -m "not integration"
        language: system
        pass_filenames: false     
```

