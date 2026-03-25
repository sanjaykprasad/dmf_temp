"""
dmf.loader
----------
Load a DMFL .dmf.yaml file from disk and parse it into a DecisionUnit model.
Raises structured errors on YAML parse failure or Pydantic validation failure.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from dmf.models import DecisionUnit


class DMFLoadError(Exception):
    """Raised when a DMFL file cannot be loaded or parsed."""
    def __init__(self, path: Path, message: str) -> None:
        self.path = path
        self.message = message
        super().__init__(f"{path}: {message}")


def load(path: Path | str) -> DecisionUnit:
    """
    Load a DMFL Decision Unit definition from a YAML file.

    Args:
        path: Path to the .dmf.yaml file.

    Returns:
        A validated DecisionUnit instance.

    Raises:
        DMFLoadError: If the file cannot be read, parsed, or validated.
    """
    path = Path(path)

    if not path.exists():
        raise DMFLoadError(path, "file not found")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise DMFLoadError(path, f"YAML parse error: {exc}") from exc

    if not isinstance(raw, dict):
        raise DMFLoadError(path, "DMFL file must be a YAML mapping at the top level")

    try:
        return DecisionUnit.model_validate(raw)
    except ValidationError as exc:
        # Reformat Pydantic errors into a readable string
        messages = "; ".join(
            f"{' → '.join(str(loc) for loc in e['loc'])}: {e['msg']}"
            for e in exc.errors()
        )
        raise DMFLoadError(path, f"validation failed: {messages}") from exc


def load_directory(path: Path | str) -> dict[str, DecisionUnit]:
    """
    Load all .dmf.yaml files from a directory.

    Returns:
        Dict mapping file path string → DecisionUnit.
        Files that fail to load are collected and raised together.
    """
    path = Path(path)
    results: dict[str, DecisionUnit] = {}
    errors: list[DMFLoadError] = []

    for yaml_file in sorted(path.glob("**/*.dmf.yaml")):
        try:
            results[str(yaml_file)] = load(yaml_file)
        except DMFLoadError as exc:
            errors.append(exc)

    if errors:
        combined = "\n".join(f"  {e}" for e in errors)
        raise DMFLoadError(path, f"{len(errors)} file(s) failed to load:\n{combined}")

    return results
