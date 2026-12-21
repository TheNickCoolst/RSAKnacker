from __future__ import annotations

from algorithms.base import Factorizer


class CustomIdeaTemplate(Factorizer):
    """
    Vorlage für neue eigene RSA-Cracking-Ideen (Stand: Factorizer + Registry).

    Anleitung:
    1. Kopiere diese Datei, z. B. nach `algorithms/idea_hybrid_v1.py`.
    2. Gib `name` einen kurzen, eindeutigen Namen (z. B. "idea_hybrid_v1").
    3. Setze eine nichtleere `description` für `--list-algorithms`.
    4. Setze `category = "idea"`. `"baseline"` ist nur für Referenzverfahren da.
    5. Implementiere `factor(self, n: int) -> tuple[int, int] | None`.
       Rückgabe: `None` (kein Faktor gefunden) oder `(p, q)` mit
       `1 < p < n`, `1 < q < n` und `p * q == n`. `verify_factors` prüft das.
    6. Optional: Setze in jedem `factor`-Aufruf `self.last_stats` als
       `dict[str, int]` mit Messwerten (siehe QuadraticSieveFactorizer).
    7. Registriere die Klasse in `algorithms/__init__.py` in `ALGORITHMS`
       unter einem Schlüssel, der gleich `name` ist.
    """

    name = "custom_idea_template"
    description = "Template for testing new RSA factorization ideas."
    category = "idea"

    def __init__(self) -> None:
        self.last_stats: dict[str, int] = {}

    def factor(self, n: int) -> tuple[int, int] | None:
        """Raise until a custom factorization idea is implemented."""
        self.last_stats = {"steps": 0}
        raise NotImplementedError("Implement your custom factorization idea here.")
