from collections.abc import Mapping, Callable, Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable, Literal, TypeAlias

from utils.safety import clamp

FuzzifiedVars: TypeAlias = dict[str, dict[str, float]]

@runtime_checkable
class FuzzySet(Protocol):
    @property
    def name(self) -> str: ...
    def membership(self, element: float) -> float: ...

@runtime_checkable
class MonotonicFuzzySet(Protocol):
    """Tsukamoto inference requires consequent sets whose membership can be inverted."""
    @property
    def name(self) -> str: ...
    def membership(self, element: float) -> float: ...
    def inverse(self, alpha: float) -> float: ...

@dataclass(frozen=True)
class Universe:
    upper_bound: float
    lower_bound: float

    def __post_init__(self):
        if self.lower_bound >= self.upper_bound:
            raise ValueError(
                f"Universe upper bound: {self.upper_bound} must be greater "
                f"than lower bound: {self.lower_bound}."
            )

@dataclass(frozen=True)
class FuzzyCondition:
    variable: str
    term: str

@dataclass(frozen=True)
class FuzzyRule:
    antecedents: tuple[FuzzyCondition, str]
    consequent: FuzzyCondition
    operator: Literal["AND", "OR"] = "AND"
    weight: float = 1.0

    def __post__init__(self):
        if not self.antecedents:
            raise ValueError("A rule needs at least one antecedent")
        if self.operator not in ("AND", "OR"):
            raise ValueError(f"{self.operator} is not a valid operator. Must be an element of (AND, OR).")
        if not 0.0 <= self.weight <= 1.0:
            raise ValueError(f"Rule weight must be between [0, 1], got {self.weight}")