# humanizer-de

[humanizer](https://github.com/blader/humanizer) von blader, mit deutscher Beschreibung und deutschen Auslösern.
Ein GitHub-Job holt jeden Morgen das Original und baut daraus die Fassung in `plugin/`.

Was anders ist als im Original:

1. Die `description` im Kopf ist deutsch, damit der Skill auch bei deutschen Bitten anspringt.
2. Im ersten Absatz steht zusätzlich „Do not make anything up.“

Alles andere ist wortgleich mit dem Original. Lizenz: MIT, wie das Original (`plugin/LICENSE`).

## Einbinden

```
/plugin marketplace add Aphillyated52/humanizer-de
/plugin install humanizer@humanizer-de
```

Von Hand neu bauen: `python3 scripts/aktualisiere.py <pfad-zum-klon-von-blader/humanizer>`

## Veröffentlichen nur per Pull Request

Das claude.ai-Konto (Cowork, claude.ai) holt neue Fassungen von selbst nur, wenn ein Pull Request nach `main` übernommen wird. Ein direkter Push kommt dort nicht an (anthropics/claude-code, Fehlerbericht 93825, Stand 28.12.2026).
