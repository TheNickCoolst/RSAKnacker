---
name: Neue Idee
about: Schlage eine neue RSA-Faktorisierungsidee oder Verbesserung für das Leaderboard vor
title: "[Idee] "
labels: enhancement
assignees: ""
---

## Idee

Kurzer Name und ein Satz zur Grundidee.

## Motivation

Warum soll diese Idee getestet werden? Welche Baseline oder welches Profil soll sie schlagen?

## Verfahren

Beschreibe den Ablauf kurz und konkret:

1. Vorfilter oder schneller Start:
2. Hauptschleife oder mathematischer Kern:
3. Abbruchbedingung und Rückgabe:

## Messplan

- Profil(e): `balanced` / `close_primes` / `smooth` / `unbalanced` / `all`
- Bitgrößen oder Preset: `quick` / `standard` / `extreme` / eigene Bits
- Timeout pro Fall:
- Samples pro Bitlänge:
- Erwartete Stärken und bekannte Grenzen:

## Umsetzung

- [ ] Als `category = "idea"` in `algorithms/` angelegt
- [ ] In `algorithms/__init__.py` unter demselben Namen registriert
- [ ] `factor(n)` liefert `None` oder ein gültiges Faktorpaar; `verify_factors` besteht
- [ ] Tests für Korrektheit, kleine Eingaben, Primzahlen und Grenzfälle ergänzt
- [ ] README oder IDEAS bei Bedarf aktualisiert

## Zusätzliche Hinweise

Literatur, Messwerte oder Links, falls vorhanden.
