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

    Praxis-Beispiele:
    - Schneller Vorfilter, dann bestehende Idee nutzen: Probedivision bis 100
      und danach `PollardRhoFactorizer` aufrufen. So bleiben kleine Faktoren
      günstig und der allgemeine Fall bleibt abgedeckt:

      ```python
      from algorithms.pollard_rho import PollardRhoFactorizer

      class IdeaSmallThenRho(Factorizer):
          name = "idea_small_then_rho"
          description = "Small trial division, then Brent Rho."
          category = "idea"

          def factor(self, n: int) -> tuple[int, int] | None:
              self.last_stats = {"steps": 0}
              for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29):
                  if n % p == 0 and p < n:
                      self.last_stats = {"steps": 1}
                      return p, n // p
              return PollardRhoFactorizer().factor(n)
      ```
    - Messwerte für den Report: Setze `self.last_stats` mit Zählern wie
      `steps`, `sieved` oder `curves` in jedem `factor`-Aufruf. Der Report
      ignoriert das Feld, aber Tests und eigene Auswertungen können es lesen.
    - Größere Vorlagen: `algorithms/fermat_lehman.py` zeigt eine kurze
      mathematische Idee, `algorithms/hybrid_idea_v1.py` ein Portfolio aus
      mehreren Stufen, `algorithms/quadratic_sieve.py` die Speicherung von
      Laufzeitstatistik.
    - Registrierung nach dem Kopieren:

      ```python
      from algorithms.idea_small_then_rho import IdeaSmallThenRho

      ALGORITHMS["idea_small_then_rho"] = IdeaSmallThenRho()
      ```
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
