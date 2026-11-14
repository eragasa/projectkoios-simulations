"""Resolve exact plane-wave DFT pseudopotentials from a local library."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from projectkoios.simulations.dft.pseudopotential.model import (
    DftPwPseudopotential,
)


class PseudopotentialNotFoundError(LookupError):
    """Report an undeclared or unavailable required pseudopotential artifact."""


class PseudopotentialIntegrityError(ValueError):
    """Report a library artifact that fails its declared byte identity."""


@dataclass(frozen=True, slots=True)
class PseudopotentialLibrary:
    """Resolve one exact pseudopotential path beneath an explicit local root.

    Resolution never chooses a pseudopotential by element, filename, or library
    ordering. The caller supplies the complete artifact identity; this object
    returns only a verified local path.
    """

    root: Path

    def __post_init__(self) -> None:
        if not isinstance(self.root, Path):
            raise TypeError("root must be a Path")
        if not self.root.is_absolute() or ".." in self.root.parts:
            raise ValueError("root must be absolute without parent traversal")
        if self.root.is_symlink() or not self.root.is_dir():
            raise ValueError("root must be an existing nonsymlink directory")

    def resolve(self, pseudopotential: DftPwPseudopotential) -> Path:
        """Return a verified local path for one exact pseudopotential."""
        if not isinstance(pseudopotential, DftPwPseudopotential):
            raise TypeError("pseudopotential must be a DftPwPseudopotential")
        if self.root.is_symlink() or not self.root.is_dir():
            raise PseudopotentialNotFoundError(
                f"pseudopotential library root is unavailable: {self.root}"
            )
        candidates = tuple(sorted(self.root.rglob(pseudopotential.filename)))
        verified = tuple(
            path
            for path in candidates
            if _matches_required_artifact(self.root, path, pseudopotential)
        )
        if verified:
            return verified[0]
        if candidates:
            raise PseudopotentialIntegrityError(
                "files with the required pseudopotential filename were found, but "
                "none matched its byte size and SHA-256: "
                f"{pseudopotential.filename} beneath {self.root}"
            )
        raise PseudopotentialNotFoundError(
            "required pseudopotential filename is unavailable beneath the library: "
            f"{pseudopotential.filename} beneath {self.root}"
        )


def _matches_required_artifact(
    root: Path,
    path: Path,
    required: DftPwPseudopotential,
) -> bool:
    current = path.parent
    while current != root:
        if current.is_symlink():
            return False
        current = current.parent
    if not path.is_file():
        return False
    resolved_root = root.resolve(strict=True)
    resolved_path = path.resolve(strict=True)
    if not resolved_path.is_relative_to(resolved_root):
        return False
    if resolved_path.stat().st_size != required.byte_size:
        return False
    return _sha256(resolved_path) == required.sha256


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
