import math
from dataclasses import dataclass
from typing import List

from fuzzy_pkg.types import FuzzySet


class __Inference:
    def __init__(self):
        pass

    def fuzzify_all(self):
        pass

    def _build_sample_points(self):
        pass

class Sugeno(__Inference):
    def __init__(self):
        pass


class Mamdani(__Inference):
    def __init__(self):
        pass

    def _firing_strength(self):
        pass

    def _optimize(self):
        pass

    def _implicate(self):
        pass

    def _aggregate(self):
        pass

    def defuzzify(self):
        pass

class LinguisticVariable:
    def __init__(self, name: str, universe: tuple[float, float]):
        lo, hi = universe
        if lo >= hi:
            raise ValueError(f"{name}: universe lower bound (lo) must be below upper bound (hi).")
        self.name = name
        self.universe = universe
        self.terms: dict[str, FuzzySet] = {}

    def add_term(self, term_name: str, fuzzy_set: FuzzySet) -> None:
        pass

    def fuzzify(self, x: float) -> dict[str, float]:
        """
        Return membership degree [0, 1] for each crisp value.

        :param x: floating point input value.
        :return: fuzzy values.
        """

        lo, hi = self.universe
        x = clamp(x, lo, hi)

        memberships: dict[str, float] = {}

        for term, s in self.terms.items():
            degree = s.membership(x)
            memberships[term] = degree
        return memberships


@dataclass(frozen=True)
class FuzzyRule:
    antecedents: tuple[FuzzyCondition, str]
    consequent: FuzzyCondition
    operator: Literal["AND"] | Literal["OR"] = "AND"
    weight: float = 1.0

@dataclass(frozen=True)
class FuzzyCondition:
    variable: str
    term: str