
def blend(recommendations: list[tuple[float, float, float]]) -> tuple[float, float]:
    """
    Weighted average of behaviour recommendations.

    :param recommendations: list of (weight, velocity, turn_rate).
    :returns: blended (velocity, turn_rate), or (0.0, 0.0) if every weight is 0.
    """
    velocity_numerator = 0.0
    turn_rate_numerator = 0.0
    denominator = 0.0

    for weight, velocity, turn_rate in recommendations:
        velocity_numerator += weight * velocity
        turn_rate_numerator += weight * turn_rate
        denominator += weight

    if denominator <= 0.0:
        return 0.0, 0.0

    return velocity_numerator / denominator, turn_rate_numerator / denominator

