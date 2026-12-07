from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class State:
    player: int  # exactly one set bit
    boxes: int   # one set bit per box
