#!/usr/bin/env python3
"""
Student: Byron Rembert
Robot: Robot 1 - MasterPi
Dance Title: MasterPi Robot Dance Routine
Signature Move: The Tornado
Target Duration: about 1 minute 50 seconds (final floor timing required)

CSCI 485 MasterPi ROS 2 dance routine.
"""

import time
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Point
from std_msgs.msg import Int32, String

import HiwonderSDK.Board as Board


class MasterPiDance(Node):
    def __init__(self):
        super().__init__('masterpi_dance')

        self.drive_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.arm_pub = self.create_publisher(Point, '/arm/target', 10)
        self.gripper_pub = self.create_publisher(Int32, '/gripper', 10)
        self.rgb_pub = self.create_publisher(String, '/ultrasonic/command', 10)

        # Arm poses kept close to the poses used in the class arm example.
        self.HOME = (0.0, 0.0, 18.0)
        self.RIGHT = (5.0, 6.0, 18.0)
        self.LEFT = (-5.0, 6.0, 18.0)
        self.HIGH = (0.0, 5.0, 21.0)
        self.RIGHT_HIGH = (4.0, 5.0, 20.0)
        self.LEFT_HIGH = (-4.0, 5.0, 20.0)
        self.LOW = (0.0, 7.0, 16.5)

    # -------------------- BASE HELPERS --------------------
    def stop(self):
        msg = Twist()
        for _ in range(3):
            self.drive_pub.publish(msg)
            time.sleep(0.05)

    def move_for(self, x=0.0, y=0.0, z=0.0, duration=1.0):
        """Publish a Twist for a fixed duration, then stop."""
        msg = Twist()
        msg.linear.x = float(x)
        msg.linear.y = float(y)
        msg.angular.z = float(z)

        end_time = time.monotonic() + duration
        while rclpy.ok() and time.monotonic() < end_time:
            self.drive_pub.publish(msg)
            time.sleep(0.05)
        self.stop()

    def forward_step(self, duration=1.8):
        self.move_for(x=0.10, duration=duration)

    def backward_step(self, duration=1.8):
        self.move_for(x=-0.10, duration=duration)

    def slide_left(self, duration=1.8):
        self.move_for(y=0.10, duration=duration)

    def slide_right(self, duration=1.8):
        self.move_for(y=-0.10, duration=duration)

    def spin_left(self, duration=1.8):
        self.move_for(z=0.30, duration=duration)

    def spin_right(self, duration=1.8):
        self.move_for(z=-0.30, duration=duration)

    # -------------------- ARM / GRIPPER --------------------
    def arm_position(self, x, y, z):
        msg = Point()
        msg.x = float(x)
        msg.y = float(y)
        msg.z = float(z)
        self.arm_pub.publish(msg)

    def smooth_arm(self, poses, step_time=0.55):
        """Move through a list of arm poses with short pauses."""
        for pose in poses:
            self.arm_position(*pose)
            time.sleep(step_time)

    def arm_wiggle(self, repeats=2):
        """Reusable opening/finale left-right arm signal."""
        for _ in range(repeats):
            self.arm_position(*self.LEFT)
            time.sleep(0.55)
            self.arm_position(*self.RIGHT)
            time.sleep(0.55)
        self.arm_position(*self.HOME)
        time.sleep(0.6)

    def gripper(self, pulse):
        msg = Int32()
        msg.data = int(pulse)
        self.gripper_pub.publish(msg)
        time.sleep(0.5)

    def gripper_open(self):
        self.gripper(2000)

    def gripper_close(self):
        self.gripper(1500)

    # -------------------- RGB / SOUND --------------------
    def rgb_test(self):
        """Ask the ultrasonic node to run its red/green/blue LED test."""
        msg = String()
        msg.data = 'RGB_TEST'
        self.rgb_pub.publish(msg)

    def beep(self, duration=0.12):
        Board.setBuzzer(1)
        time.sleep(duration)
        Board.setBuzzer(0)

    # -------------------- REUSABLE CHOREOGRAPHY --------------------
    def mecanum_step(self):
        """Six-movement base phrase."""
        self.forward_step(1.5)
        self.slide_left(1.4)
        self.spin_left(1.3)
        self.backward_step(1.5)
        self.slide_right(1.4)
        self.spin_right(1.3)

    def opening(self):
        self.get_logger().info('OPENING SEQUENCE')
        self.stop()

        # Recognizable three-beep opening.
        for _ in range(3):
            self.beep(0.12)
            time.sleep(0.15)

        self.rgb_test()
        self.gripper_open()
        self.gripper_close()
        self.arm_wiggle(2)
        time.sleep(1.0)

    def base_showcase(self):
        self.get_logger().info('BASE MOVEMENT SHOWCASE')
        self.forward_step(2.0)
        self.backward_step(2.0)
        self.slide_left(2.0)
        self.slide_right(2.0)
        self.spin_left(2.0)
        self.spin_right(2.0)

    def arm_wave(self):
        self.get_logger().info('SMOOTH ARM WAVE')
        self.smooth_arm([
            self.RIGHT_HIGH,
            self.HIGH,
            self.LEFT_HIGH,
            self.LOW,
            self.HOME,
        ], 0.85)
        time.sleep(1.0)

    def gripper_beat(self):
        self.get_logger().info('GRIPPER BEAT')
        self.gripper_open()
        self.beep(0.10)
        self.gripper_close()
        self.gripper_open()
        self.beep(0.10)
        self.gripper_close()

    def tornado(self):
        """Signature move: The Tornado - base, arm, gripper, RGB and sound."""
        self.get_logger().info('SIGNATURE MOVE: THE TORNADO')
        self.rgb_test()
        self.beep(0.18)
        self.gripper_open()
        self.arm_position(*self.RIGHT_HIGH)
        time.sleep(0.6)

        # Compound diagonal translation + rotation.
        self.move_for(x=0.08, y=0.08, z=0.28, duration=2.2)
        self.arm_position(*self.LEFT_HIGH)
        self.beep(0.12)
        self.move_for(x=-0.08, y=-0.08, z=-0.28, duration=2.2)

        self.gripper_close()
        self.arm_position(*self.HOME)
        time.sleep(0.8)

    def full_spin(self):
        """Timed approximate 360-degree spin; final floor calibration may be needed."""
        self.get_logger().info('360 SPIN')
        self.rgb_test()
        self.arm_position(*self.HIGH)
        time.sleep(0.6)
        # 2*pi / 0.45 is about 14 seconds in ideal angular velocity.
        self.move_for(z=0.45, duration=(2.0 * math.pi / 0.45))
        self.arm_position(*self.HOME)
        time.sleep(0.6)

    def technical_sequence(self):
        """10-20 second coordinated technical challenge."""
        self.get_logger().info('TECHNICAL CHALLENGE')
        self.rgb_test()
        self.beep(0.12)
        self.gripper_open()
        self.arm_position(*self.RIGHT)
        time.sleep(0.5)

        self.move_for(x=0.08, y=-0.08, z=0.20, duration=2.4)
        self.arm_position(*self.LEFT_HIGH)
        self.gripper_close()
        self.move_for(y=0.10, z=-0.22, duration=2.4)

        self.rgb_test()
        self.arm_position(*self.LOW)
        self.gripper_open()
        self.move_for(x=-0.08, y=0.08, z=0.20, duration=2.4)

        self.arm_position(*self.HIGH)
        self.beep(0.16)
        self.gripper_close()
        self.move_for(x=0.07, z=-0.22, duration=2.4)
        self.arm_position(*self.HOME)
        time.sleep(0.8)

    def second_dance_phrase(self):
        self.get_logger().info('SECOND DANCE PHRASE')
        self.arm_position(*self.LEFT)
        self.move_for(x=0.09, z=0.18, duration=2.0)
        self.arm_position(*self.RIGHT)
        self.move_for(x=-0.09, z=-0.18, duration=2.0)
        self.smooth_arm([self.LEFT_HIGH, self.RIGHT_HIGH, self.HOME], 0.7)
        self.slide_left(1.5)
        self.slide_right(1.5)

    def finale(self):
        self.get_logger().info('FINALE')
        self.stop()
        self.rgb_test()
        self.gripper_open()
        self.arm_wiggle(2)
        self.gripper_close()

        # Three-part finishing sound.
        self.beep(0.12)
        time.sleep(0.15)
        self.beep(0.12)
        time.sleep(0.15)
        self.beep(0.40)

        self.arm_position(*self.HIGH)
        time.sleep(1.5)
        self.stop()
        self.get_logger().info('MasterPi Robot Dance Routine COMPLETE')

    def perform(self):
        self.get_logger().info('Starting MasterPi Robot Dance Routine - Byron Rembert')
        self.opening()
        self.base_showcase()
        self.mecanum_step()
        self.arm_wave()
        self.gripper_beat()
        self.tornado()
        self.full_spin()
        self.technical_sequence()
        self.mecanum_step()
        self.second_dance_phrase()
        self.finale()


def main(args=None):
    rclpy.init(args=args)
    node = MasterPiDance()
    try:
        # Give publishers time to connect before autonomous choreography begins.
        time.sleep(1.0)
        node.perform()
    except KeyboardInterrupt:
        node.get_logger().info('Dance interrupted.')
    finally:
        node.stop()
        Board.setBuzzer(0)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
