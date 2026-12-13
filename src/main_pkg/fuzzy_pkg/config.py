from pathlib import Path

import yaml

from fuzzy_pkg.fuzzy_set import TriangularFuzzySet
from fuzzy_pkg.types import FuzzyCondition, FuzzyRule, Universe

CONFIG_DIR = Path(__file__).resolve().parent
CONFIG_PATH = CONFIG_DIR / "wf_cfg.yml"
RULES_PATH = CONFIG_DIR / "wf_rules.yml"


def read_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)

    if data is None:
        return {}
    return data


def load_universe(bounds) -> Universe:
    lower, upper = bounds
    return Universe(lower_bound=float(lower), upper_bound=float(upper))


def load_sets(sets_cfg: dict) -> dict[str, TriangularFuzzySet]:
    """Each set is a triangle [left, peak, right]."""
    sets = {}
    for term, points in sets_cfg.items():
        left, peak, right = points
        sets[term] = TriangularFuzzySet(float(left), float(peak), float(right))
    return sets


def load_input_config(cfg: dict) -> dict:
    return {
        "error_universe": load_universe(cfg["error_universe"]),
        "rate_universe": load_universe(cfg["rate_universe"]),
        "error_sets": load_sets(cfg["error_sets"]),
        "rate_sets": load_sets(cfg["rate_sets"]),
    }


def load_gains(gains_cfg: dict) -> dict[str, dict[str, float]]:
    gain_table = {}
    for term, gains in gains_cfg.items():
        term_gains = {}
        for name, value in gains.items():
            term_gains[name] = float(value)
        gain_table[term] = term_gains
    return gain_table


def load_condition(condition_cfg: dict) -> FuzzyCondition:
    return FuzzyCondition(
        variable=condition_cfg["variable"],
        term=condition_cfg["term"],
    )


def load_rule(rule_cfg: dict) -> FuzzyRule:
    antecedents = []
    for condition_cfg in rule_cfg["if"]:
        antecedents.append(load_condition(condition_cfg))

    return FuzzyRule(
        antecedents=tuple(antecedents),
        consequent=load_condition(rule_cfg["then"]),
        operator=rule_cfg.get("operator", "AND"),
        weight=float(rule_cfg.get("weight", 1.0)),
    )


def load_rules(rules_cfg: list) -> tuple[FuzzyRule, ...]:
    rules = []
    for rule_cfg in rules_cfg:
        rules.append(load_rule(rule_cfg))
    return tuple(rules)


_config = read_yaml(CONFIG_PATH)

error_terms = tuple(_config["terms"]["error"])
rate_terms = tuple(_config["terms"]["rate"])
output_terms = tuple(_config["terms"]["output"])
gain_names = tuple(_config["terms"]["gains"])

VELOCITY_CONFIG = load_input_config(_config["velocity_config"])
STEERING_CONFIG = load_input_config(_config["steering_config"])
VELOCITY_GAINS = load_gains(_config["velocity_gains"])
STEERING_GAINS = load_gains(_config["steering_gains"])

rules = load_rules(read_yaml(RULES_PATH).get("rules"))


# Obstacle avoidance controller.
OA_CONFIG_PATH = CONFIG_DIR / "oa_cfg.yml"
OA_RULES_PATH = CONFIG_DIR / "oa_rules.yml"


def load_input_variables(inputs_cfg: dict) -> dict:
    """Each named input has a Universe and its fuzzy sets."""
    variables = {}
    for name, variable_cfg in inputs_cfg.items():
        variables[name] = {
            "universe": load_universe(variable_cfg["universe"]),
            "sets": load_sets(variable_cfg["sets"]),
        }
    return variables


_oa_config = read_yaml(OA_CONFIG_PATH)

oa_output_terms = tuple(_oa_config["terms"]["output"])
oa_output_names = tuple(_oa_config["terms"]["outputs"])
OA_INPUTS = load_input_variables(_oa_config["inputs"])
OA_OUTPUT_TABLE = load_gains(_oa_config["output_table"])

oa_rules = load_rules(read_yaml(OA_RULES_PATH).get("rules"))
