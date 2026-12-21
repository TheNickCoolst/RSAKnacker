## Änderung

Beschreibe kurz, was sich ändert und warum.

## Bezug

- IDEAS.md: #
- Verwandte Issues oder PRs:

## Checkliste

- [ ] `python3 -m pytest -q`
- [ ] `python3 -m ruff check .`
- [ ] `python3 -m ruff format --check .`
- [ ] `python3 -m mypy`
- [ ] `python3 .github/scripts/slop_guard.py --all`
- [ ] `python3 .github/scripts/slop_guard.py --base HEAD` (oder `--files` für geänderte Dateien)
- [ ] Tests für neues Verhalten oder Fehlerfälle ergänzt
- [ ] JSON-/CLI-/Report-Ausgaben geprüft, falls betroffen
- [ ] README, `CHANGELOG.md` und `IDEAS.md` bei Bedarf aktualisiert
- [ ] Keine unerwarteten Änderungen an Workflows oder Rechten

## Tests und Hinweise

Welche Befehle liefen lokal, und gibt es offene Punkte oder bewusste Ausnahmen?
