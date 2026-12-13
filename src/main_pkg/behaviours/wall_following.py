import math
from enum import Enum

from pidc_pkg.pidc import PIDController

class WallFollowStates(Enum):
    TURN_LEFT = 0,
    SEARCH_FOR_WALL = 1,
    FOLLOW_WALL = 2

class FollowWall:
    def __init__(self,
                 target: float,
                 pid: PIDController,
                 cruise_velocity: float = 0.2,
                 min_velocity: float = 0.05,
                 search_velocity_ratio: float = 0.4,
                 max_turn_rate: float = 1.0,
                 corner_turn_rate: float = 0.8,
                 search_turn_rate: float = 0.5,
                 front_margin: float = 0.2,
                 wall_lost_distance: float | None = None,
                 lookahead_distance: float = 0.3,
                 angle_between_rays: float = math.radians(45),
                 slowdown_turn_rate: float | None = None,
                 max_sensor_range: float = 3.5,
                 margin: float=0.2,
                 ):
        self.search_velocity = search_velocity_ratio * cruise_velocity
        self.state = WallFollowStates.FOLLOW_WALL
        self.target = target
        self.pid = pid
        self.pid.out_limits = (-max_turn_rate, max_turn_rate)
        self.cruise_velocity = cruise_velocity
        self.min_velocity = min_velocity
        self.search_velocity_ratio = search_velocity_ratio
        self.corner_turn_rate = corner_turn_rate
        self.search_turn_rate = search_turn_rate
        self.front_margin = front_margin
        self.wall_lost_distance = wall_lost_distance
        self.lookahead_distance = lookahead_distance
        self.angle_between_rays = angle_between_rays
        self.slowdown_turn_rate = slowdown_turn_rate
        self.max_sensor_range = max_sensor_range
        self.margin = margin
        self.lidar_ray_diff: float = 0.0
        self.front_stop_distance = target + front_margin

        if wall_lost_distance is None:
            wall_lost_distance = 2.0 * target
        self.wall_lost_distance = wall_lost_distance

        if slowdown_turn_rate is None:
            slowdown_turn_rate = max_turn_rate / 2.0
        self.slowdown_turn_rate = slowdown_turn_rate

    def _check_valid_sensor_input(self, distance: float | None) -> bool:
        if distance is None:
            return False

        if not math.isfinite(distance):
            return False

        if distance <= 0.0:
            return False

        if distance > self.max_sensor_range:
            return False

        return True

    def _gaussian_slowdown(self, turn_rate: float) -> float:
        """Gaussian function to handle graceful decline in straight line velocity as robot turning rate increases."""
        exponent = -(turn_rate ** 2) / (2.0 * self.slowdown_turn_rate ** 2)
        slowdown_factor = math.exp(exponent)

        v = self.cruise_velocity * slowdown_factor

        # Prevents bug where robot just fully stops in tight turn angles.
        if v < self.min_velocity:
            v = self.min_velocity

        return v

    def _get_wall_distance(self, rd: float, ahead_rd: float | None) -> float:
        """
        Gets distance to the wall the robot will be after moving further forward.

        :param rd: right distance from wall.
        :param ahead_rd: right distance from wall up ahead.
        :return: distance from wall as floating point value.
        """
        if not self._check_valid_sensor_input(ahead_rd):
            return rd

        side_reach = ahead_rd * math.cos(self.angle_between_rays)
        forward_reach = ahead_rd * math.sin(self.angle_between_rays)

        right_side_lidar_diff = side_reach - rd

        angle_to_wall = math.atan2(right_side_lidar_diff, forward_reach)
        curr_wall_distance = rd * math.cos(angle_to_wall)

        lookahead_differential = self.lookahead_distance * math.sin(angle_to_wall)

        compute_distance = curr_wall_distance + lookahead_differential
        return compute_distance

    def behaviour_state(self, fd: float, rd: float,
                        ahead_rd: float | None = None) -> tuple[float, float]:
        """State Machine for Wall Following behaviour. """

        # Check if obstacle in front of robot.
        front_blocked = False
        if self._check_valid_sensor_input(fd):
            if fd <= self.front_stop_distance:
                front_blocked = True

        # Check if the right wall has ended (e.g. corner or hole in wall).
        lost_wall = False
        if not self._check_valid_sensor_input(rd):
            lost_wall = True
        elif rd > self.wall_lost_distance:
            lost_wall = True

        # Select behaviour state.
        if front_blocked:
            new_state = WallFollowStates.TURN_LEFT
        elif lost_wall:
            new_state = WallFollowStates.SEARCH_FOR_WALL
        else:
            new_state = WallFollowStates.FOLLOW_WALL

        # Clears stale integrals / derivatives when switching behaviour states to prevent
        # lingering gains polluting future output.
        if new_state != self.state:
            self.pid.reset()
            self.state = new_state

        if self.state == WallFollowStates.TURN_LEFT:
            return 0.0, self.corner_turn_rate
        if self.state == WallFollowStates.SEARCH_FOR_WALL:
            return self.search_velocity, -self.search_turn_rate

        wall_distance = self._get_wall_distance(rd, ahead_rd)
        turn_rate = self.pid.control(self.target, wall_distance)
        velocity = self._gaussian_slowdown(turn_rate)
        return velocity, turn_rate





