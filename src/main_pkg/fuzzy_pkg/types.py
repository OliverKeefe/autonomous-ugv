from typing import TypeAlias, Set

from fuzzy_pkg.fuzzy_set import (
    TrapezoidalFuzzySet,
    GaussianFuzzySet,
    SingletonFuzzySet,
    TriangularFuzzySet,
    SigmoidalFuzzySet
)

# Type alias for Fuzzy Sets.
FuzzySet: TypeAlias = TrapezoidalFuzzySet | GaussianFuzzySet | SingletonFuzzySet \
                     | TriangularFuzzySet | SigmoidalFuzzySet