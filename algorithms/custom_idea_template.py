from __future__ import annotations

from algorithms.base import Factorizer


class CustomIdeaTemplate(Factorizer):
    """
    Vorlage für neue eigene RSA-Cracking-Ideen.

    Anleitung:
    1. Kopiere diese Datei, z. B. nach `algorithms/idea_hybrid_v1.py`.
    2. Gib `name` einen kurzen, eindeutigen Namen (z. B. "idea_hybrid_v1").
    3. Setze `category = "idea"`.
    4. Implementiere `factor(self, n: int) -> tuple[int, int] | None`.
    5. Registriere die Klasse in `algorithms/__init__.py`.
    """

    name = "custom_idea_template"
    description = "Template for testing new RSA factorization ideas."
    category = "idea"

    def factor(self, n: int) -> tuple[int, int] | None:
        raise NotImplementedError("Implement your custom factorization idea here.")
