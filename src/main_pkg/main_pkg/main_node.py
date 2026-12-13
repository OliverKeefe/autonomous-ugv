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
from behaviours.wall_following import FollowWall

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

behaviour_controller_ = None
wall_follower_ = None
fuzzy_wall_follower_ = None
avoidance_ = None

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


#Basic movement method
def movement():
    global regions_, tracker_, turn_dir_, pid_velocity_, pid_steer_
    regions = regions_

    #print(tracker_.visionDebug()) # Debug camera print, similar to the LiDAR print below, to be used for the Camera functionality.
    print(f"[LiDAR]  Left: {regions['left']:.2f} | Front: {regions['front']:.2f}\n | Right: {regions['right']:.2f}\n")

    msg = Twist()

    # By default, robot starts following right wall using fuzzy logic tunning of the PID controller.
    ref_velocity, ref_turn_rate = fuzzy_wall_follower_.behaviour_state(regions['front'], regions['right'],regions['front_right'])

    # Fuzzy obstacle avoidance takes over as obstacles get closer.
    oa_velocity, oa_turn_rate = avoidance_.behaviour_state(regions['front_left'], regions['front'], regions['front_right'])
    oa_weight = avoidance_.activation(regions['front_left'], regions['front'], regions['front_right'])
    ref_weight = 1.0 - oa_weight

    velocity, turn_rate = blend([
        (oa_weight, oa_velocity, oa_turn_rate),
        (ref_weight, ref_velocity, ref_turn_rate),
    ])
    msg.linear.x = velocity
    msg.angular.z = turn_rate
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
    global pub_, mynode_, tracker_, pid_steer_, pid_velocity_, wall_follower_, fuzzy_wall_follower_, avoidance_

    pid_wall_ = PIDController(kp=1.0, ki=0.0, kd=0.2, dt=0.1)  # starting gains, tune these
    wall_follower_ = FollowWall(target=0.4, pid=pid_wall_)
    fuzzy_wall_follower_ = FuzzyFollowWall(target=0.4, pid=pid_wall_)
    avoidance_ = ObstacleAvoidance()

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
