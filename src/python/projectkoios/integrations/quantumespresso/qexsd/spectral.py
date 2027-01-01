"""Native QEXSD output band declarations and source indices."""

import math
from dataclasses import dataclass
from enum import StrEnum


class QexsdBandChannel(StrEnum):
    """A source block, not an assignment of spin to a spinor eigenstate."""

    unspecified = "unspecified"
    scalar = "scalar"
    up = "up"
    down = "down"
    spinor = "spinor"


@dataclass(frozen=True, slots=True, kw_only=True)
class QexsdBandLayout:
    """Retain the actual output fields, including an absent LSDA total."""

    lsda: bool | None
    noncolin: bool | None
    spinorbit: bool | None = None
    nbnd: int | None = None
    nbnd_up: int | None = None
    nbnd_dw: int | None = None

    def __post_init__(self) -> None:
        for flag in (self.lsda, self.noncolin, self.spinorbit):
            if flag is not None and type(flag) is not bool:
                raise TypeError("QEXSD spin flags must be bool or None")
        if (self.lsda is None) != (self.noncolin is None) or (
            self.lsda is None and self.spinorbit is not None
        ):
            raise ValueError("QEXSD spin flags require both lsda and noncolin")
        if self.lsda and self.noncolin:
            raise ValueError("lsda and noncolin cannot both be true")
        if self.spinorbit and not self.noncolin:
            raise ValueError("spinorbit requires noncolin")
        for count in (self.nbnd, self.nbnd_up, self.nbnd_dw):
            if count is not None and (type(count) is not int or count <= 0):
                raise ValueError("QEXSD band dimensions must be positive integers")
        if self.lsda:
            if self.nbnd is not None or self.nbnd_up is None or self.nbnd_dw is None:
                raise ValueError("LSDA requires nbnd_up and nbnd_dw without nbnd")
        elif self.nbnd is None or self.nbnd_up is not None or self.nbnd_dw is not None:
            raise ValueError("single-block QEXSD requires only nbnd")

    @property
    def blocks(self) -> tuple[tuple[QexsdBandChannel, int], ...]:
        """Return channel labels and widths in XML row order."""
        if self.nbnd_up is not None and self.nbnd_dw is not None:
            return (
                (QexsdBandChannel.up, self.nbnd_up),
                (QexsdBandChannel.down, self.nbnd_dw),
            )
        if self.nbnd is None:
            raise ValueError("missing QEXSD band dimensions")
        if self.noncolin is None:
            return ((QexsdBandChannel.unspecified, self.nbnd),)
        channel = QexsdBandChannel.spinor if self.noncolin else QexsdBandChannel.scalar
        return ((channel, self.nbnd),)

    @property
    def row_width(self) -> int:
        """Total number of entries in one spatial k-point row."""
        return sum(width for _, width in self.blocks)

    @property
    def uniform_band_count(self) -> int | None:
        """Per-channel width for rectangular consumers, not the LSDA sum."""
        if self.nbnd_up != self.nbnd_dw:
            return None
        return self.nbnd if self.nbnd is not None else self.nbnd_up


@dataclass(frozen=True, slots=True, kw_only=True)
class QexsdBandLevel:
    """One native level with one-based spatial and within-block indices."""

    k_point_index: int
    channel: QexsdBandChannel
    band_index: int
    eigenvalue: float
    occupation: float | None

    def __post_init__(self) -> None:
        for index in (self.k_point_index, self.band_index):
            if type(index) is not int or index <= 0:
                raise ValueError("native indices must be positive integers")
        if type(self.channel) is not QexsdBandChannel:
            raise TypeError("channel must be a QexsdBandChannel")
        if type(self.eigenvalue) is not float or not math.isfinite(self.eigenvalue):
            raise ValueError("eigenvalue must be a finite float")
        if self.occupation is not None and (
            type(self.occupation) is not float or not math.isfinite(self.occupation)
        ):
            raise ValueError("occupation must be a finite float or None")
