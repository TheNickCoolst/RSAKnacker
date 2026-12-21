from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_dockerfile_exists_and_has_required_instructions() -> None:
    path = ROOT / "Dockerfile"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "FROM python:" in text
    assert "WORKDIR /app" in text
    assert "COPY requirements.txt requirements-dev.txt" in text
    assert "pip install" in text
    assert "build-essential" in text
    assert "g++" in text
    assert "native/libfast_factor.so" in text


def test_devcontainer_json_is_valid_and_references_dockerfile() -> None:
    path = ROOT / ".devcontainer" / "devcontainer.json"
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["name"]
    build = data["build"]
    assert build["dockerfile"] == "../Dockerfile"
    assert build["context"] == ".."
    assert "postCreateCommand" in data
    assert "python" in data["postCreateCommand"]
