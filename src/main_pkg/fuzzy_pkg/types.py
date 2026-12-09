from collections.abc import Mapping, Callable, Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable, Literal

from utils.safety import clamp

""" Operator alias """
AggregateOperator = Callable[[Sequence,[float]], float]
Memberships = Mapping[str, Mapping[str, float]]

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

class FuzzyVariable:
    def __init__(self, name: str, universe: Universe, *fuzzy_sets: FuzzySet):
        self._fuzzy_sets: dict[str, FuzzySet] = \
            {fuzzy_set.name: fuzzy_set for fuzzy_set in fuzzy_sets}
        self.name = name
        self.universe = universe
        self._terms: dict[str, FuzzySet] = {}

    @property
    def terms(self) -> Mapping[str, FuzzySet]:
        return self._terms

    def __getitem__(self, term: str) -> dict[str, FuzzySet]:
        return self._terms

    def add_term(self, fs: FuzzySet) -> None:
        """
        Add a new linguistic term to Fuzzy Variable.

        :param fs: a FuzzySet.
        """
        if fs.name in self._terms:
            raise ValueError(f"{self.name}: term '{fs.name}' is already defined.")
        self._terms[fs.name] = fs

    def fuzzify(self, x: float) -> dict[str, float]:
        """
        Return membership degree [0, 1] for each crisp value.

        :param x: floating point input value.
        :return: fuzzy values.
        """
        lo, hi = self.universe.lower_bound, self.universe.upper_bound
        x = clamp(x, lo, hi)
        return {name: fs.membership(x) for name, fs in self._terms.items()}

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