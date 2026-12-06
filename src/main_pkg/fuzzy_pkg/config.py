from pathlib import Path
import yaml

def load_config_tuples(obj):
    if isinstance(obj, dict):
        return {k: _as_tuples(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return tuple(_as_tuples(v) for v in obj)
    return obj

def load_rules(raw_rules):
    rules = {}
    for r in raw_rules or []:
        key = (r["error"], r["rate"])
        rules[key] = r["output"]

    return rules

data = load_config_tuples(yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8")))
RULES = load_rules(data.get("rules"))
VELOCITY_CONFIG = data["velocity_config"]
STEERING_CONFIG = data["steering_config"]