from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class State:
    players: tuple[int, ...]
    presents: int
    scores: tuple[int, ...]
    current_player: int = 0
    remaining_turns: int | None = None
    consecutive_passes: int = 0
