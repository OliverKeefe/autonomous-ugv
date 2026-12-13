from fuzzy_pkg.config import (
    error_terms, rate_terms, output_terms, gain_names, rules,
)
from fuzzy_pkg.types import FuzzyRule

from fuzzy_pkg.types import FuzzifiedVars
from utils.safety import clamp

"""
The reason there are two fuzzification functions that ostensibly appear to do the same thing
that exist here are because of premature abstraction on my part. 
"""

def fuzzify(error: float, error_rate: float ,
            cfg: dict) -> dict[str, dict[str, float]]:
    """ Convert crisp error and error-rate into membership degrees. """

    err_universe = cfg["error_universe"]
    rate_universe = cfg["rate_universe"]
    err = clamp(error, err_universe.lower_bound, err_universe.upper_bound)
    rate = clamp(error_rate, rate_universe.lower_bound, rate_universe.upper_bound)

    error_memberships = {}
    for term in error_terms:
        fuzzy_set = cfg["error_sets"][term]
        error_memberships[term] = fuzzy_set.membership(err)

    rate_memberships = {}
    for term in rate_terms:
        fuzzy_set = cfg["rate_sets"][term]
        rate_memberships[term] = fuzzy_set.membership(rate)

    return {"error": error_memberships, "rate": rate_memberships}

def fuzzify_inputs(inputs: dict[str, float],
                   variables: dict) -> dict[str, dict[str, float]]:
    """
    Converts crisp inputs into fuzzy membership degrees.

    :param inputs: a dictionary with the key input name, corresponding to it's associated crisp value.
    :param variables: a dictionary with the key input name, and it's corresponding universe and fuzzy sets.
    """
    fuzzified = {}
    for name, value in inputs.items():
        universe = variables[name]["universe"]
        clamped = clamp(value, universe.lower_bound, universe.upper_bound)

        memberships = {}
        for term, fuzzy_set in variables[name]["sets"].items():
            memberships[term] = fuzzy_set.membership(clamped)
        fuzzified[name] = memberships

    return fuzzified

def calc_err_rate(curr_err: float, prev_err: float| None) -> float:
    if prev_err is None:
        return 0.0
    return curr_err - prev_err

def rule_strength(rule: FuzzyRule, f: FuzzifiedVars) -> float:
    """Calculates the firing strength of a rule: AND == min, OR == max, scaled by weight."""
    degrees = []
    for condition in rule.antecedents:
        degree = f[condition.variable][condition.term]
        degrees.append(degree)

    if rule.operator == "AND":
        strength = min(degrees)
    else:
        strength = max(degrees)

    return strength * rule.weight

def infer(f: FuzzifiedVars, rule_base: tuple[FuzzyRule, ...] | None = None,
          terms: tuple[str, ...] | None = None) -> dict[str, float]:
    """rule_base and terms default to the wall following rules and output terms."""
    if rule_base is None:
        rule_base = rules
    if terms is None:
        terms = output_terms

    strengths = {}
    for term in terms:
        strengths[term] = 0.0

    for rule in rule_base:
        strength = rule_strength(rule, f)
        output_term = rule.consequent.term
        strengths[output_term] = max(strengths[output_term], strength)

    return strengths

def defuzzify(strengths: dict[str, float], gain_table: dict,
              fallback: dict, output_names: tuple[str, ...] | None = None,
              terms: tuple[str, ...] | None = None) -> dict[str, float]:
    """output_names and terms default to the wall following gain names and output terms."""
    if output_names is None:
        output_names = gain_names
    if terms is None:
        terms = output_terms

    total = sum(strengths.values())
    if total <= 0.0:
        fallback_gains = {}
        for name in output_names:
            fallback_gains[name] = float(fallback[name])
        return fallback_gains

    gains = {}
    for name in output_names:
        weighted_gains = []
        for term in terms:
            weighted_gains.append(strengths[term] * gain_table[term][name])
        weighted_total = sum(weighted_gains)
        gains[name] = weighted_total / total
    return gains

def fuzzy_pid(error: float, error_rate_value: float, config: dict,
                         gain_table: dict, fallback: dict) -> dict[str, float]:
    """Return new kp, ki, kd values."""
    fuzzified = fuzzify(error, error_rate_value, config)
    strengths = infer(fuzzified)
    gains = defuzzify(strengths, gain_table, fallback)

    return gains