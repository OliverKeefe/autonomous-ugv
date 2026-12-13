from behaviours.wall_following import FollowWall, WallFollowStates
from fuzzy_pkg.config import STEERING_CONFIG, STEERING_GAINS
from fuzzy_pkg.fuzzy_controller import fuzzy_pid, calc_err_rate


class FuzzyFollowWall(FollowWall):
    """FollowWall whose PID gains are tuned by the fuzzy logic controller."""

    def __init__(self, *args,
                 fuzzy_config: dict = STEERING_CONFIG,
                 gain_table: dict = STEERING_GAINS,
                 **kwargs):
        super().__init__(*args, **kwargs)
        self.fuzzy_config = fuzzy_config
        self.gain_table = gain_table
        self.prev_error: float | None = None

    def behaviour_state(self, fd: float, rd: float,
                        ahead_rd: float | None = None) -> tuple[float, float]:
        """ FuzzyFollowWall's behaviour state machine is largely the same as FollowWall's,
        however, the proportional, integral and derivative gains are tuned using FLC.

        :param fd: front distance, between front of robot and any potential obstacles.
        :param rd: right distance between robot and wall.
        :param ahead_rd: front right distance between robot and the wall section to it's 2 O'Clock.
        :returns: velocity and turn rate.
        """
        if self._check_valid_sensor_input(rd):
            wall_distance = self._get_wall_distance(rd, ahead_rd)
            self._tune_pid(wall_distance)

        velocity, turn_rate = super().behaviour_state(fd, rd, ahead_rd)

        # The PID is reset when leaving wall following, so the error rate starts fresh too.
        if self.state != WallFollowStates.FOLLOW_WALL:
            self.prev_error = None

        return velocity, turn_rate

    def _tune_pid(self, wall_distance: float) -> None:
        """Set the PID's kp, ki, kd from the fuzzy controller's output.

        :params wall_distance: predicted distance between the wall and the robot.
        """
        error = self.target - wall_distance
        error_rate = calc_err_rate(error, self.prev_error)
        self.prev_error = error

        current_gains = {
            "kp": self.pid.curr_kp(),
            "ki": self.pid.curr_ki(),
            "kd": self.pid.curr_kd(),
        }

        gains = fuzzy_pid(error, error_rate, self.fuzzy_config,
                          self.gain_table, current_gains)

        self.pid.update_kp(gains["kp"])
        self.pid.update_ki(gains["ki"])
        self.pid.update_kd(gains["kd"])
