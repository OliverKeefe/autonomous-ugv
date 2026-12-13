from fuzzy_pkg.config import (
    OA_INPUTS, OA_OUTPUT_TABLE, oa_output_names, oa_output_terms, oa_rules,
)
from fuzzy_pkg.fuzzy_controller import fuzzify_inputs, infer, defuzzify


class ObstacleAvoidance:
    """Fuzzy logic obstacle avoidance using the front, front-left and front-right distances."""

    def __init__(self, fallback_velocity: float = 0.0,
                 fallback_turn_rate: float = 0.0):
        self.fallback = {
            "velocity": fallback_velocity,
            "turn_rate": fallback_turn_rate,
        }

    def behaviour_state(self, fl: float, f: float,
                        fr: float) -> tuple[float, float]:
        fuzzified = self._fuzzify(fl, f, fr)
        strengths = infer(fuzzified, oa_rules, oa_output_terms)
        outputs = defuzzify(strengths, OA_OUTPUT_TABLE, self.fallback,
                            oa_output_names, oa_output_terms)

        return outputs["velocity"], outputs["turn_rate"]

    def activation(self, fl: float, f: float, fr: float) -> float:
        fuzzified = self._fuzzify(fl, f, fr)

        near_degrees = []
        for memberships in fuzzified.values():
            near_degrees.append(memberships["near"])
        return max(near_degrees)

    def _fuzzify(self, fl: float, f: float,
                 fr: float) -> dict[str, dict[str, float]]:
        crisp_inputs = {
            "front_left": fl,
            "front": f,
            "front_right": fr,
        }
        return fuzzify_inputs(crisp_inputs, OA_INPUTS)
