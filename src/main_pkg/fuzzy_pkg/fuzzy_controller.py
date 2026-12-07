from fuzzy_pkg.fuzzy_set import TriangularFuzzySet
from fuzzy_pkg.fuzzy_var import FuzzyVariable
from fuzzy_pkg.rules import FuzzyRule
from fuzzy_pkg.universe import Universe
from fuzzy_pkg.condition import FuzzyCondition
from utils.safety import clamp

"""Linguistic Terms for FuzzyController"""
ERROR_TERMS = ("negative", "zero", "positive")
RATE_TERMS = ("falling", "steady", "rising")
OUTPUT_TERMS = ("low", "medium", "high")
GAIN_NAMES = ("kp", "ki", "kd")

VELOCITY_CONFIG = {
    "error_universe": (-0.6, 4.4),
    "rate_universe": (-1.0, 1.0),
    "error_sets": {
        # triangle(left, peak, right)
        "negative": (-1.2, -0.6, 0.0),
        "zero": (-0.3, 0.0, 0.3),
        "positive": (0.0, 0.6, 5.0),
    },
    "rate_sets": {
        "falling": (-1.5, -1.0, 0.0),
        "steady": (-0.3, 0.0, 0.3),
        "rising": (0.0, 1.0, 1.5),
    },
}

STEERING_CONFIG = {
    "error_universe": (-2.0, 2.0),
    "rate_universe": (-2.0, 2.0),
    "error_sets": {
        "negative": (-3.0, -2.0, 0.0),
        "zero": (-0.5, 0.0, 0.5),
        "positive": (0.0, 2.0, 3.0),
    },
    "rate_sets": {
        "falling": (-3.0, -2.0, 0.0),
        "steady": (-0.5, 0.0, 0.5),
        "rising": (0.0, 2.0, 3.0),
    },
}

RULES = {
    ("negative", "falling"): "high",
    ("negative", "steady"): "high",
    ("negative", "rising"): "medium",
    ("zero", "falling"): "medium",
    ("zero", "steady"): "low",
    ("zero", "rising"): "medium",
    ("positive", "falling"): "medium",
    ("positive", "steady"): "high",
    ("positive", "rising"): "high",
}

VELOCITY_GAINS = {
    "low": {"kp": 0.15, "ki": 0.0, "kd": 0.0},
    "medium": {"kp": 0.20, "ki": 0.0, "kd": 0.0},
    "high": {"kp": 0.28, "ki": 0.0, "kd": 0.0},
}

STEERING_GAINS = {
    "low": {"kp": 0.20, "ki": 0.0, "kd": 0.40},
    "medium": {"kp": 0.30, "ki": 0.0, "kd": 0.80},
    "high": {"kp": 0.40, "ki": 0.0, "kd": 1.00},
}

def fuzzify(error: float, error_rate:float ,
            cfg: dict) -> dict[str, dict[str, float]]:
    """ Convert crisp error and error-rate into membership degrees. """
    err_lo, err_hi = cfg["error_universe"]
    rate_lo, rate_hi = cfg["rate_universe"]
    err = clamp(error, err_lo, err_hi)
    rate = clamp(error_rate, rate_lo, rate_hi)

    error_memberships = {
        term: TriangularFuzzySet(*cfg["error_sets"][term]).membership(err)
        for term in ERROR_TERMS
    }
    rate_memberships = {
        term: TriangularFuzzySet(*cfg["rate_sets"][term]).membership(rate)
        for term in RATE_TERMS
    }

    return {"error": error_memberships, "rate": rate_memberships}

def calc_err_rate(curr_err: float, prev_err: float| None) -> float:
    if prev_err is None:
        return 0.0
    return curr_err - prev_err

def _firing_strengths():
    pass

def error_rate():
    pass

def infer(fuzzified_vars: dict[str, dict[str, float]]) -> dict[str, float]:
    #TODO: Refactor out to _firing_strengths function
    strengths = {term: 0.0 for term in OUTPUT_TERMS}

    for (error_term, rate_term), output_term in RULES.items():
        strength = min(
            fuzzified_vars["error"][error_term],
            fuzzified_vars["rate"][rate_term],
        )
        strengths[output_term] = max(strengths[output_term], strength)

    return strengths

def defuzzify(strengths: dict[str, float], gain_table: dict,
              fallback: dict) -> dict[str, float]:

    total = sum(strengths.values())
    if total <= 0.0:
        return {name: float(fallback[name]) for name in GAIN_NAMES}

    gains = {}
    for name in GAIN_NAMES:
        weighted_total = sum(
            strengths[term] * gain_table[term][name] for term in OUTPUT_TERMS
        )
        gains[name] = weighted_total / total
    return gains

def fuzzy_pid(error: float, error_rate_value: float, config: dict,
                         gain_table: dict, fallback: dict,
                         verbose: bool = False) -> dict[str, float]:
    """Return new kp, ki, kd values."""
    if verbose:
        print("Input error:", round(error, 3), "| rate:", round(error_rate_value, 3))
        print()

    fuzzified = fuzzify(error, error_rate_value, config)
    if verbose:
        print("Fuzzification")
        for term in ERROR_TERMS:
            print("  Error", term + ":", round(fuzzified["error"][term], 2))
        for term in RATE_TERMS:
            print("  Rate ", term + ":", round(fuzzified["rate"][term], 2))
        print()

    if verbose:
        print("Rules")
        print("  IF error is E AND rate is R THEN gains are OUTPUT_TERM")
        for (e_term, r_term), out_term in RULES.items():
            print(f"    ({e_term:8s}, {r_term:7s}) -> {out_term}")
        print()

    strengths = infer(fuzzified)
    if verbose:
        print("Inference")
        for term in OUTPUT_TERMS:
            print(" ", term, "strength:", round(strengths[term], 2))
        print()

    gains = defuzzify(strengths, gain_table, fallback)
    if verbose:
        print("Defuzzification")
        print("  kp:", round(gains["kp"], 4))
        print("  ki:", round(gains["ki"], 4))
        print("  kd:", round(gains["kd"], 4))

    return gains