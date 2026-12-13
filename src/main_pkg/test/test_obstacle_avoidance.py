import math

from behaviours.avoid_obstacle import ObstacleAvoidance
from blender.blended_behaviour import blend

CLEAR = 3.0


def test_all_clear_has_no_activation_and_drives_straight():
    oa = ObstacleAvoidance()
    velocity, turn_rate = oa.behaviour_state(CLEAR, CLEAR, CLEAR)

    assert oa.activation(CLEAR, CLEAR, CLEAR) == 0.0
    assert math.isclose(turn_rate, 0.0, abs_tol=1e-9)
    assert velocity > 0.0


def test_followed_wall_alone_does_not_activate():
    # Following the right wall at 0.4 m puts the front-right ray at ~0.57 m.
    oa = ObstacleAvoidance()
    assert oa.activation(CLEAR, CLEAR, 0.57) == 0.0


def test_obstacle_front_right_turns_left_and_slows():
    oa = ObstacleAvoidance()
    velocity, turn_rate = oa.behaviour_state(CLEAR, 0.3, 0.2)

    assert oa.activation(CLEAR, 0.3, 0.2) > 0.5
    assert turn_rate > 0.0
    assert velocity < 0.2


def test_obstacle_front_left_turns_right():
    oa = ObstacleAvoidance()
    velocity, turn_rate = oa.behaviour_state(0.2, 0.3, CLEAR)

    assert turn_rate < 0.0


def test_blend_full_weight_returns_that_behaviour():
    assert blend([(1.0, 0.1, 0.5), (0.0, 0.2, -0.3)]) == (0.1, 0.5)
    assert blend([(0.0, 0.1, 0.5), (1.0, 0.2, -0.3)]) == (0.2, -0.3)


def test_blend_no_weight_stops():
    assert blend([(0.0, 0.1, 0.5), (0.0, 0.2, -0.3)]) == (0.0, 0.0)
