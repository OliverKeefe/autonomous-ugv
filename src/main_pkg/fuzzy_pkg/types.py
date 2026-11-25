from typing import Protocol, runtime_checkable

@runtime_checkable
class FuzzySet(Protocol):
    def membership(self, x: float) -> float: ...
