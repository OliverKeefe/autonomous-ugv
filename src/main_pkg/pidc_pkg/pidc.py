import time
import pidc_pkg.types as t
import pidc_pkg.utils as utils


class PIDController:
    """
    Proportional-Integral-Derivative Controller.

    :ivar kp: Proportional Gain, scales strength of reaction to the current error.
    :ivar ki: Integral Gain, scales how strongly the controller reacts to an error built up over time interval.
    :ivar kd: Derivative Gain, sets strength of reaction to the errors rate of change.
    :ivar dt: Delta Time, used to get exact, monotonic time now at start of control execution.
    :ivar prev_err: Error from previous PID control execution.
    :ivar integral: The sum of the error multiplied by delta time.
    :ivar out_limits: The clamped universe of the controller output, represents physical limits of motors / actuators.
    :ivar integral_limits: The universe of the raw integral value before ki (integral gains) is applied.
    :ivar _last_time: monotonic time stamp of previous call to measure real delta time.
    :ivar _prev_measured: Previous measurement.
    :ivar candidate: Temporary value of the next integral (before being run through integral_clamp()).
    """
    def __init__(self, kp=0.0, ki=0.0, kd=0.0,
                 out_limits=(-1e9, 1e9), integral_limits=(-1.0, 1.0), dt=0.0):
        self.kp = kp
        self.ki= ki
        self.kd = kd
        self.dt: t.DeltaTime = dt
        self.prev_err = 0
        self.integral = 0
        self.out_limits = out_limits
        self.integral_limits = integral_limits
        self._last_time = None
        self._prev_measured = None
        self.candidate = None

    def control(self, setpoint, measured_val):
        """
        Proportional-Integral-Derivative control.

        Time is measured from a monotonic clock and clamped between a milisecond and 500
        milliseconds.

        :param setpoint: Target value.
        :param measured_val: Current measured value of the control computation.
        :returns: Control value as floating point clamped to universe of out_limits.
        """
        # now must be monotonic not time.Time as monotonic cant go backwards.
        now = time.monotonic()

        if self._last_time is not None:
            dt = now - self._last_time
        else:
            dt = self.dt
        dt = max(1e-3, min(dt, 0.5))
        self._last_time = now

        err = setpoint - measured_val

        derivative = 0.0
        if self._prev_measured is not None:
            derivative = -(measured_val - self._prev_measured) / dt
        self._prev_measured = measured_val
        self.prev_err = err

        _proportional = self.kp * err
        _integral = self.integral
        _derivative = self.kd * derivative

        out_lo, out_hi = self.out_limits
        integral_lo, integral_hi = self.integral_limits

        self.candidate = max(integral_lo, min(integral_hi, (self.integral + (err * dt))))
        self.integral_clamp(_proportional, out_hi, out_lo, _derivative, err)

        _integral = self.ki * self.integral
        control = max(out_lo, min(out_hi, _proportional + _integral + _derivative))

        return control

    def integral_clamp(self, p, ohi, olo, d, e):
        """
        Integral clamp is a helper method that safeguards against 'Integral Windup'.
        The method uses a conditional statement to read a candidate integral value and reject
        said value, if it would push the output further into the direction of the error.

        This is a phenomenon caused by full actuator saturation while error rate is
        continuously returned, thus causing the robot to massively overcompensate at
        a delayed rate; a good example within the context of Limo4's is their propensity
        to shoot off into an obstacle, or, in the case suffered in an earlier lab, massively
        slow down to a full stop because of 2 or more LiDAR readings telling the robot to
        avoid an obstacle.

        :param p: proportional gains.
        :param ohi: out limits upperbound value.
        :param olo: out limits lowerbound value.
        :param d: derivative gains.
        :param e: error.
        """
        if (p + self.ki * self.candidate + d > ohi and e > 0) or \
                (p + self.ki * self.candidate + d < olo and e < 0):
            self.candidate = self.integral
        self.integral = self.candidate

    def reset(self):
        """
        Resets class state attributes whose existing state would pollute future outputs
        and cause unpredictable movement behaviour (or just completely broken movement).
        """
        self.integral = 0.0
        self.prev_err = 0
        self._prev_measured = None
        self._last_time = None
        self.candidate = None

    def update_kp(self, new_kp):
        self.kp = new_kp

    def curr_kp(self):
        return self.kp

    def update_ki(self, new_ki):
        self.ki = new_ki

    def curr_ki(self):
        return self.ki

    def update_kd(self, new_kd):
        self.kd = new_kd

    def curr_kd(self):
        return self.kd

    def update_dt(self, new_dt):
        self.dt = new_dt

    def curr_dt(self):
        return self.dt