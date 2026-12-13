#!/usr/bin/env python3
import time
import traceback
from typing import Dict

from behaviours.fuzzy_wall_following import FuzzyFollowWall
from behaviours.avoid_obstacle import ObstacleAvoidance
from blender.blended_behaviour import blend
from fuzzy_pkg.fuzzy_controller import fuzzy_pid, calc_err_rate
from main_pkg.args import mode_argument
mode_argument()

import rclpy
import math

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import LaserScan

from main_pkg.marker_node import MarkerTracker

from pidc_pkg.pidc import PIDController

from utils.safety import clamp

mynode_ = None
pub_ = None
regions_ = {
    'left': 0,
    'right': 0,
    'front_left': 0,
    'front_right': 0,
    'front1': 0,
    'front2': 0,
}
twstmsg_ = None
count = 0
tracker_ = None  # Global tracker reference
target_yaw_ = None
last_scan_ = 0.0
yaw_ = 0.0
odometer_velocity_ = 0.0
turn_dir_ = 0.0

pid_velocity_ = None
pid_steer_ = None
prev_velocity_error_ = None
prev_steering_error_ = None

def sector_range():
    pass

def timer_callback():
    global pub_, twstmsg_
    if twstmsg_ is not None:
        pub_.publish(twstmsg_)

def clbk_odometer(msg):
    global yaw_, odometer_velocity_
    q = msg.pose.pose.orientation
    yaw_ = math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))
    odometer_velocity_ = abs(msg.twist.twist.linear.x)

def clbk_laser(msg):
    global regions_, twstmsg_, count, target_yaw_, last_scan_
    last_scan_ = time.monotonic()
    print("Data Points: ", len(msg.ranges))

    regions_ = {
        'front': find_nearest(msg.ranges[120:122]),
        'right': find_nearest(msg.ranges[21:23]),
        'left': find_nearest(msg.ranges[219:221]),
        'front_left': find_nearest(msg.ranges[169:171]),
        'front_right': find_nearest(msg.ranges[69:71]),
    }

    if target_yaw_ is None:
        target_yaw_ = yaw_

    twstmsg_ = movement()

    apply_fuzzy_tuning()
    twstmsg_ = movement()

def find_nearest(list):
    f_list = filter(lambda item: item > 0.0, list)  # exclude zeros
    return min(min(f_list, default=10), 10)

def gains_of(pid):
    """Snapshot a PID's current gains, used as the fuzzy fallback."""
    return {
        'kp': pid.curr_kp(),
        'ki': pid.curr_ki(),
        'kd': pid.curr_kd(),
    }


def apply_fuzzy_tuning():
    """Four-step fuzzy tuning for the velocity and steering PIDs."""
    global prev_velocity_error_, prev_steering_error_

    if pid_velocity_ is None or pid_steer_ is None:
        return

    velocity_error = regions_['front'] - 0.6
    left = min(regions_['left'], 2.0)
    right = min(regions_['right'], 2.0)
    steering_error = left - right

    velocity_rate = calc_err_rate(velocity_error, prev_velocity_error_)
    steering_rate = calc_err_rate(steering_error, prev_steering_error_)

    prev_velocity_error_ = velocity_error
    prev_steering_error_ = steering_error

    velocity_gains = fuzzy_pid(
        velocity_error,
        velocity_rate,
        VELOCITY_CONFIG,
        VELOCITY_GAINS,
        gains_of(pid_velocity_),
    )
    steering_gains = fuzzy_pid(
        steering_error,
        steering_rate,
        STEERING_CONFIG,
        STEERING_GAINS,
        gains_of(pid_steer_),
    )

    pid_velocity_.update_kp(velocity_gains['kp'])
    pid_velocity_.update_ki(velocity_gains['ki'])
    pid_velocity_.update_kd(velocity_gains['kd'])

    pid_steer_.update_kp(steering_gains['kp'])
    pid_steer_.update_ki(steering_gains['ki'])
    pid_steer_.update_kd(steering_gains['kd'])


#Basic movement method
def movement():
    global regions_, tracker_, turn_dir_, pid_velocity_, pid_steer_
    regions = regions_

    #print(tracker_.visionDebug()) # Debug camera print, similar to the LiDAR print below, to be used for the Camera functionality.

    print(f"[LiDAR]  Left: {regions['left']:.2f} | Front: {regions['front']:.2f}\n | Right: {regions['right']:.2f}\n")

    msg = Twist()

    if regions['front'] <= 0.5 or (turn_dir_ != 0.0 and regions['front'] < 0.8):
        if turn_dir_ == 0.0:  # decides once when entering.
            turn_dir_ = 1.0 if regions['left'] > regions['right'] else -1.0
            pid_steer_.reset()
            pid_velocity_.reset()
            prev_steering_error_ = None
            prev_velocity_error_ = None
        msg.linear.x = 0.0
        msg.angular.z = 0.8 * turn_dir_
    else:
        turn_dir_ = 0.0
        l_side = min(regions['left'], 2.0)
        r_side = min(regions['right'], 2.0)
        msg.angular.z = clamp(pid_steer_.control(0.0, r_side - l_side), -0.5, 0.5)
        msg.linear.x = clamp(pid_velocity_.control(regions['front'], 0.6), 0.05, 0.2)
    return msg

def really_basic_controller(r):
    """
    Temporary, just exists to prove the network connection
    to the physical robot actually works.
    """
    if r['front'] < 0.6:
        return -0.8
    if r['left'] < 0.4:
        return -0.5
    if r['right'] < 0.4:
        return 0.5
    if r['left'] < 0.4 and r['right'] < 0.4:
        return 0.0

    return 0.0

def stop():
    global mynode_
    msg = Twist()
    msg.angular.z = 0.0
    msg.linear.x = 0.0
    return msg

def main():
    global pub_, mynode_, tracker_, pid_steer_, pid_velocity_

    rclpy.init()
    mynode_ = rclpy.create_node('reading_laser')

    # PID Controller
    pid_steer_ = PIDController(kp=0.3, ki=0.0, kd=0.8, out_limits=(-0.5, 0.5), dt=0.1)

    pid_velocity_ = PIDController(kp=0.2, ki=0.0, kd=0.0, out_limits=(0.0, 0.2),
                                  integral_limits=(-0.6, 0.6), dt=0.1)

    mynode_.create_subscription(Odometry, '/odom', clbk_odometer, 10)

    # Initialise the vision tracker on the existing node
    tracker_ = MarkerTracker(mynode_)

    qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)

    # publisher for twist velocity messages
    pub_ = mynode_.create_publisher(Twist, '/cmd_vel', 10)
    
    # subscribe to laser topic
    sub = mynode_.create_subscription(LaserScan, '/scan', clbk_laser, qos)

    timer_period = 0.2  # seconds
    timer = mynode_.create_timer(timer_period, timer_callback)

    #pid_ctrl = PIDController
    #pid_ctrl.control()

    # Run and handle interrupts
    try:
        rclpy.spin(mynode_)
    except Exception as e:
        print(e)
        traceback.print_exc()
        stop()  # stop the robot
    finally:
        mynode_.destroy_timer(timer)
        mynode_.destroy_node()


if __name__ == '__main__':
    main()
