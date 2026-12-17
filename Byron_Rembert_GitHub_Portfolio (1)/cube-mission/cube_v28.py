#!/usr/bin/env python3
"""CSCI 485 MasterPi autonomous color mission v16 (bounded commit + stationary post-delivery inspection), ROS 2 Humble.
Instructor shows one RED/GREEN/BLUE cube close to center of camera at startup.
No keyboard color request. Once read, remove presentation cube from close-up
and robot searches for that color only. Place delivery zone at START for this
configuration. Base return is open-loop and must be calibrated on the floor.

Test first without --motion. Then --motion with wheels raised; finally floor.
Requires running gripper and base controller nodes and /camera/image_raw.
"""
import argparse
import json
from pathlib import Path
import time
from collections import deque
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Point
from sensor_msgs.msg import Image
from std_msgs.msg import Int32, String
from cv_bridge import CvBridge

COLORS = {
    'RED': [((0, 95, 60), (12, 255, 255)), ((168, 95, 60), (179, 255, 255))],
    'GREEN': [((35, 60, 45), (88, 255, 255))],
    'BLUE': [((90, 65, 45), (135, 255, 255))],
}
HOME = (1.0, 6.0, 16.0)

class Mission(Node):
    def __init__(self, args):
        super().__init__('masterpi_cube_visual_mission')
        self.a = args
        self.bridge = CvBridge()
        self.frame = None
        self.frame_time = 0.0
        self.seq = 0
        self.pub_drive = self.create_publisher(Twist, '/cmd_vel', 10)
        self.pub_grip = self.create_publisher(Int32, '/gripper', 10)
        self.pub_arm = self.create_publisher(Point, '/arm/target', 10)
        self.pub_led = self.create_publisher(String, '/ultrasonic/command', 10)
        self.sub_image = self.create_subscription(Image, '/camera/image_raw', self.image_cb, 10)
        self.sub_arm_status = self.create_subscription(String, '/arm/status', self.arm_cb, 10)
        self.arm_status = ''
        self.state = 'STARTUP'
        self.entered = time.monotonic()
        self.last_tick = self.entered
        self.run_started = self.entered
        self.color = None
        self.color_votes = deque(maxlen=16)
        self.last_target = None
        self.last_seen = 0.0
        self.target = None
        self.aligned_since = None
        self.prepared = False
        self.phase = 0
        self.near_frames = 0
        self.search_frames = 0
        self.search_last_seq = -1
        self.phase_at = 0.0
        self.path = []
        self.reverse = []
        self.reverse_index = 0
        self.reverse_remaining = 0.0
        self.return_reason = ''
        self.retries = 0
        self.verify_frames = 0
        self.verified = False
        self.delivery_backup_logged = False
        self.commit_started = 0.0
        self.commit_reason = ""
        self.commit_last_seq = -1
        self.commit_frames = 0
        self.commit_last_seen = 0.0
        self.post_inspection_reported = False
        self.post_seen_frames = 0
        self.post_far_frames = 0
        self.post_near_frames = 0
        self.search_sweep = 0.0
        self.vision_last_seq = -1
        self.vision_pause_until = 0.0
        self.vision_turn_until = 0.0
        self.vision_turn_direction = 0.0
        self.align_previous_error = None
        self.align_stalled_turns = 0
        self.turn_polarity = 1.0
        self.last_turn_error = None
        self.last_turn_direction = 0.0
        self.vision_frame_after = 0.0
        self.camera_intervals = deque(maxlen=30)
        self.last_camera_arrival = 0.0
        self.search_direction = 1
        self.search_hold_until = 0.0
        self.search_target_seen = 0.0
        self.search_target_err = 0.0
        self.post_last_seq = -1
        self.post_inspection_ready_at = 0.0
        self.post_inspection_frame_time = 0.0
        self.pickup_attempted = False
        self.close_lock_at = 0.0
        self.close_lock_floor = None
        self.close_lock_fraction = 0.0
        self.grip_attempt_count = 0
        self.total_grip_cycles = 0
        self.approach_entry_target = None
        self.approach_entry_time = 0.0
        self.approach_occluded_forward = 0.0
        self.approach_visible_frames = 0
        self.approach_last_visible_seq = -1
        self.approach_last_centered = False
        self.near_distance_frames = 0
        self.near_distance_last_seq = -1
        self.last_verify_seq = -1
        self.last_report = 0.0
        self.arm_command_at = 0.0
        self.board = None
        self.paper_last_seq = -1
        self.paper_seen_frames = 0
        self.paper_lost_since = 0.0
        self.paper_last_error = None
        self.paper_strafe_polarity = 1.0
        self.paper_last_strafe_error = None
        self.paper_forward_time = 0.0
        self.paper_strafe_time = 0.0
        self.paper_delivery_committed = False
        self.paper_had_centered_forward = False
        self.paper_last_good_bottom = 0.0
        self.paper_drop_confirm = 0
        self.paper_last_diag = 0.0
        self.floor_H = None
        self.calibration_pose = None
        self.calibration_size = None
        self.calibration_points = []
        self.calibration_pixels = []
        self.calibration_active = bool(args.calibrate)
        self.calibration_pending = []
        self.calibration_grid_d = args.grid_near_cm
        self.calibration_last_log = 0.0
        self.calibration_warning = False
        self.load_floor_calibration()
        self.pose_wait_until = 0.0
        self.last_servo3 = None
        self.last_drive = (0.0, 0.0, 0.0)
        self.last_percent_report = 0.0
        self.peak_fraction = 0.0
        self.beep_phase = -1
        self.beep_started = 0.0
        self.get_logger().info('Visual mission V28: one-shot pickup, strafe alignment, forward white-paper delivery')
        self.get_logger().info('V19: using same saved calibration JSON; close at measured gripper distance')
        self.get_logger().info('Motion enabled' if args.motion else 'PREVIEW ONLY: no physical commands')

    def load_floor_calibration(self):
        """Load measured pixel/floor pairs; never fabricate camera geometry."""
        path = Path(self.a.calibration)
        if not path.exists():
            self.get_logger().warning('No floor calibration at %s. Run --calibrate first; calibrated driving is disabled.' % path)
            return
        try:
            data = json.loads(path.read_text())
            if data.get('pose_servo3') != self.a.align_servo3:
                raise ValueError('Calibration servo3 pose differs from search pose')
            points = data['points']
            if len(points) < 8:
                raise ValueError('At least 8 measured grid marks required (6 fit + 2 held out)')
            image = np.array([p['pixel'] for p in points], dtype=np.float32)
            floor = np.array([p['floor_cm'] for p in points], dtype=np.float32)
            fit_img, fit_floor = image[:-2], floor[:-2]
            H, mask = cv2.findHomography(fit_img, fit_floor, cv2.RANSAC, 3.0)
            if H is None:
                raise ValueError('Homography fit failed')
            check = cv2.perspectiveTransform(image[-2:].reshape(-1,1,2),H).reshape(-1,2)
            errors = np.linalg.norm(check-floor[-2:],axis=1)
            self.get_logger().info('CALIBRATION held-out errors %.2f cm, %.2f cm' % tuple(errors))
            if np.max(errors) > self.a.max_calibration_error_cm:
                raise ValueError('Held-out error too high; recalibrate (limit %.1f cm)' % self.a.max_calibration_error_cm)
            self.floor_H = H
            self.calibration_pose = data['pose_servo3']
            self.calibration_size = tuple(data['image_size'])
            self.get_logger().info('CALIBRATION LOADED: %s, %d marks' % (path,len(points)))
        except Exception as exc:
            self.get_logger().error('Invalid floor calibration: %s' % exc)
            self.floor_H = None

    def floor_xy(self, u, v):
        if self.floor_H is None or self.frame is None:
            return None
        h,w = self.frame.shape[:2]
        if (w,h) != self.calibration_size or self.last_servo3 != self.calibration_pose:
            return None
        p = cv2.perspectiveTransform(np.array([[[u,v]]],dtype=np.float32),self.floor_H)[0,0]
        x,y = float(p[0]),float(p[1])
        if not np.isfinite([x,y]).all() or not (-50 <= x <= 50 and 0 <= y <= 150):
            return None
        return x,y

    def calibration_click(self, event, x, y, flags, userdata):
        if event == cv2.EVENT_LBUTTONDOWN and self.calibration_active and self.frame is not None:
            if len(self.calibration_pixels) < 25:
                self.calibration_pixels.append([int(x),int(y)])
                self.get_logger().info('CALIBRATION mark %d pixel=(%d,%d)' % (len(self.calibration_pixels),x,y))

    def save_calibration(self):
        # Grid columns 0..4, rows 0..4, left to right and near to far.
        # Save only the measured points clicked in that same order.
        n=len(self.calibration_pixels)
        if n < 8:
            self.get_logger().error('Need at least 8 clicked marks; got %d' % n)
            return
        if n > 25:
            self.get_logger().error('Too many marks')
            return
        points=[]
        for i,pixel in enumerate(self.calibration_pixels):
            c=i%5;r=i//5
            points.append({'pixel':pixel,'floor_cm':[round((c-2)*5.3975,4),round(self.a.grid_near_cm+r*6.985,4)]})
        if n != 25:
            self.get_logger().error('For unambiguous grid order, click all 25 intersections, left-to-right in each row, near row first. Have %d.' % n)
            return
        data={'pose_servo3':self.a.align_servo3,'image_size':[self.frame.shape[1],self.frame.shape[0]],'grid_near_cm':self.a.grid_near_cm,'points':points}
        Path(self.a.calibration).write_text(json.dumps(data,indent=2)+'\n')
        self.get_logger().info('Saved measured calibration: %s. Restart to validate held-out marks.' % self.a.calibration)

    def image_cb(self, msg):
        try:
            self.frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            self.frame_time = time.monotonic()
            if self.last_camera_arrival:
                self.camera_intervals.append(self.frame_time-self.last_camera_arrival)
            self.last_camera_arrival = self.frame_time
            self.seq += 1
        except Exception as exc:
            self.get_logger().warning('Camera decode error: %s' % exc)

    def arm_cb(self, msg):
        self.arm_status = msg.data
        if msg.data.startswith('UNREACHABLE'):
            self.get_logger().error('Arm IK rejected target: %s' % msg.data)
            if self.a.motion:
                self.transition('STOPPED')

    def transition(self, state):
        self.stop()
        self.state = state
        self.entered = time.monotonic()
        self.aligned_since = None
        # Pose-specific camera angles. Keep calibration only at ALIGN=2300.
        pose_by_state = {'SEARCH': self.a.search_servo3,
                         'ALIGN': self.a.align_servo3,
                         'LOW_ALIGN': self.a.align_servo3,
                         'APPROACH': self.a.approach_servo3}
        if state in pose_by_state and self.a.motion:
            desired = pose_by_state[state]
            if self.last_servo3 != desired:
                if not self.set_servo3(desired):
                    return
                self.pose_wait_until = time.monotonic() + 1.3
            else:
                self.pose_wait_until = time.monotonic()
        if state == 'APPROACH':
            # ALIGN uses the calibrated 2300 pose. Preserve its last centered
            # observation across the 2100 camera-angle change.
            prev = self.target or self.last_target
            self.approach_entry_target = prev.copy() if prev is not None else None
            self.approach_entry_time = time.monotonic()
            self.approach_occluded_forward = 0.0
            self.approach_visible_frames = 0
            self.approach_last_visible_seq = -1
            self.approach_last_centered = False
        if state == 'SEARCH':
            self.close_lock_at = 0.0
            self.close_lock_floor = None
            self.close_lock_fraction = 0.0
            self.search_sweep = 0.0
            self.search_direction = 1
            self.search_hold_until = 0.0
            self.search_target_seen = 0.0
            self.search_frames = 0
        if state in ('SEARCH','ALIGN','LOW_ALIGN'):
            self.align_previous_error = None
            self.align_stalled_turns = 0
            self.last_turn_error = None
            self.vision_frame_after = 0.0
            self.vision_last_seq = -1
            self.vision_pause_until = time.monotonic() + self.a.vision_settle_seconds
            self.vision_turn_until = 0.0
        if state == 'PAPER_SEARCH':
            self.paper_last_seq = -1
            self.paper_seen_frames = 0
            self.paper_lost_since = 0.0
            self.paper_forward_time = 0.0
            self.paper_strafe_time = 0.0
            self.paper_last_strafe_error = None
            self.paper_drop_confirm = 0
            self.paper_had_centered_forward = False
            self.paper_last_good_bottom = 0.0
        if state == 'POST_DELIVERY_LOOK':
            # Reposition camera once, then discard frames captured while moving.
            self.post_inspection_ready_at = time.monotonic() + self.a.post_pose_settle_seconds
            self.post_inspection_frame_time = self.post_inspection_ready_at
            if self.a.motion and self.last_servo3 != self.a.align_servo3:
                if not self.set_servo3(self.a.align_servo3):
                    return
            self.post_seen_frames = 0
            self.post_far_frames = 0
            self.post_near_frames = 0
            self.post_last_seq = -1
            self.post_inspection_reported = False
        self.get_logger().info('STATE: %s | cube area: %.2f%% | peak: %.2f%% | pickup threshold: %.1f%%' % (
            state, 100 * (self.target['fraction'] if self.target else 0.0),
            100 * self.peak_fraction, 100 * self.a.pickup_fraction))

    def drive(self, f=0.0, s=0.0, t=0.0, dt=0.0, record=False):
        f = max(-0.035, min(0.035, float(f)))
        s = max(-0.035, min(0.035, float(s)))
        t = 0.0  # V25 never rotates; alignment uses lateral strafing
        self.last_drive = (f, s, t)
        if self.a.motion:
            msg = Twist()
            msg.linear.x, msg.linear.y, msg.angular.z = f, s, t
            self.pub_drive.publish(msg)
            if record and dt > 0 and (f or s or t):
                dt = min(dt, 0.2)
                if self.path and self.path[-1][:3] == [f, s, t]:
                    self.path[-1][3] += dt
                else:
                    self.path.append([f, s, t, dt])

    def stop(self):
        self.drive()

    def set_servo3(self, pulse, duration=1000):
        """One guarded direct-PWM path; no IK /arm/target calls anywhere."""
        pulse = int(pulse)
        if not (2000 <= pulse <= 2500 or (pulse == 600 and self.state == 'PICKUP' and self.phase == 4)):
            self.get_logger().error('BLOCKED servo 3 pulse outside permitted pose: %d' % pulse)
            self.transition('STOPPED')
            return False
        if self.a.motion:
            try:
                if self.board is None:
                    import HiwonderSDK.Board as Board
                    self.board = Board
                self.board.setPWMServoPulse(3, pulse, duration)
                self.last_servo3 = pulse
                self.get_logger().info('SERVO 3: commanded %d (pickup-only 600 permitted after gripper closes)' % pulse)
            except Exception as exc:
                self.get_logger().error('Servo 3 command failed: %s' % exc)
                self.transition('STOPPED')
                return False
        return True

    def arm_home(self):
        # Legacy recovery/delivery direct-PWM pose; NOT used for STARTUP or SEARCH_STANCE. Does NOT guarantee XYZ=(1,6,16).
        # No inverse kinematics: the old XYZ home command could overextend servo 3.
        return self.set_servo3(self.a.home_pulse)

    def arm_lower(self):
        # Pickup-only lower pose at 2000; verify clearance first.
        return self.set_servo3(self.a.lower_pulse)

    def set_buzzer(self, enabled):
        """Use the same legacy Board interface as earlier working mission code."""
        if not self.a.motion:
            return
        try:
            import HiwonderSDK.Board as Board
            Board.setBuzzer(1 if enabled else 0)
        except Exception as exc:
            self.get_logger().error('Buzzer unavailable: %s' % exc)
            self.beep_phase = 3
            # Buzzer is optional: do not prevent retrieval if it is unavailable.

    def tick_double_beep(self, now):
        """Nonblocking double beep, so ROS and camera callbacks keep running."""
        if self.beep_phase == -1:
            self.beep_phase = 0
            self.beep_started = now
            self.set_buzzer(True)
        elapsed = now - self.beep_started
        if self.beep_phase == 0 and elapsed >= .16:
            self.set_buzzer(False)
            self.beep_phase = 1
        elif self.beep_phase == 1 and elapsed >= .34:
            self.set_buzzer(True)
            self.beep_phase = 2
        elif self.beep_phase == 2 and elapsed >= .50:
            self.set_buzzer(False)
            self.beep_phase = 3
        return self.beep_phase == 3

    def arm_start_pose(self):
        """Startup/search joint pose via the same working PWM servo interface."""
        if not self.a.motion:
            return True
        try:
            if self.board is None:
                import HiwonderSDK.Board as Board
                self.board = Board
            # Match the established starting servo pulses; no /arm/target IK.
            for servo_id, pulse in ((6, 1420), (3, self.a.start_servo3), (4, 2500), (5, 2500)):
                self.board.setPWMServoPulse(servo_id, pulse, 1000)
            self.last_servo3 = self.a.start_servo3
            self.get_logger().info('START/SEARCH POSE: servo 6=1420, servo 3=%d, servo 4=2500, servo 5=2500' % self.a.start_servo3)
            return True
        except Exception as exc:
            self.get_logger().error('Startup servo command failed: %s' % exc)
            self.transition('STOPPED')
            return False

    def arm_search_stance(self):
        # Search pose is independent from startup; use guarded direct PWM.
        return self.set_servo3(self.a.search_servo3)


    def rgb_off(self):
        if self.a.motion:
            self.pub_led.publish(String(data='RGB_OFF'))
            self.get_logger().info('RGB OFF requested')

    def grip(self, pulse):
        if self.a.motion:
            self.pub_grip.publish(Int32(data=int(pulse)))

    def detect_color(self, frame, color, region=None):
        h, w = frame.shape[:2]
        x0, y0, x1, y1 = region if region else (0, 0, w, h)
        crop = frame[y0:y1, x0:x1]
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
        mask = np.zeros(hsv.shape[:2], np.uint8)
        for low, high in COLORS[color]:
            mask |= cv2.inRange(hsv, np.array(low, np.uint8), np.array(high, np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best = None
        for c in contours:
            area = cv2.contourArea(c)
            if area < max(90, self.a.min_fraction * w * h):
                continue
            bx, by, bw, bh = cv2.boundingRect(c)
            if bw < 8 or bh < 8 or max(bw / bh, bh / bw) > 1.9:
                continue
            if area / (w*h) > self.a.max_target_fraction:
                continue
            if area / max(1, bw*bh) < 0.42:
                continue
            # SEARCH/ALIGN: reject wall and large planar color patches touching image edges.
            # Mission card reading is intentionally exempt.
            if region is None and self.state in ('SEARCH','ALIGN','LOW_ALIGN','APPROACH','PREPARE'):
                if bx <= 2 or by <= 2 or bx+bw >= w-2 or by+bh >= h-2:
                    continue
                if by+bh < int(h*self.a.target_min_bottom_fraction):
                    continue
                if bw > w*.55 or bh > h*.72:
                    continue
            d = dict(x=bx+x0, y=by+y0, w=bw, h=bh, cx=bx+x0+bw/2,
                     cy=by+y0+bh/2, fraction=area/(w*h))
            d['floor'] = self.floor_xy(d['cx'],d['y']+d['h'])
            if best is None or d['fraction'] > best['fraction']:
                best = d
        return best

    def detect_paper(self):
        """Find a bright, low-saturation, approximately rectangular sheet on dark floor.
        No claim of reliable recognition on a similarly colored floor.
        """
        if self.frame is None:
            return None
        h, w = self.frame.shape[:2]
        hsv = cv2.cvtColor(self.frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array([0, 0, self.a.paper_min_brightness], np.uint8),
                           np.array([179, self.a.paper_max_saturation, 255], np.uint8))
        # The lower half is the relevant ground plane. Avoid top-wall glare.
        mask[:int(h*.28), :] = 0
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5,5), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9,9), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best = None
        for c in contours:
            area = cv2.contourArea(c)
            frac = area/(w*h)
            if not self.a.paper_min_fraction <= frac <= self.a.paper_max_fraction:
                continue
            x,y,bw,bh = cv2.boundingRect(c)
            if bw < w*.16 or bh < h*.06 or bw > w*.98:
                continue
            rect_fill = area/max(1,bw*bh)
            if rect_fill < .52:
                continue
            perimeter = cv2.arcLength(c,True)
            approx = cv2.approxPolyDP(c,.035*perimeter,True)
            if not 4 <= len(approx) <= 8:
                continue
            candidate = {'cx':x+bw/2, 'cy':y+bh/2, 'bottom':y+bh, 'fraction':frac, 'x':x, 'y':y, 'w':bw, 'h':bh}
            if best is None or frac > best['fraction']:
                best = candidate
        return best

    def read_mission(self):
        if self.frame is None:
            return
        h, w = self.frame.shape[:2]
        # Close-up presentation in center, not a distant cube in the arena.
        region = (int(w*.25), int(h*.20), int(w*.75), int(h*.80))
        options = [(color, self.detect_color(self.frame, color, region)) for color in COLORS]
        options = [(c, d) for c, d in options if d and d['fraction'] >= self.a.read_fraction]
        winner = max(options, key=lambda x:x[1]['fraction'])[0] if options else None
        self.color_votes.append(winner)
        if len(self.color_votes) >= 12:
            for color in COLORS:
                if sum(v == color for v in self.color_votes) >= 10:
                    self.color = color
                    self.get_logger().info('VISUAL MISSION CONFIRMED: ' + color + ' (other colors ignored)')
                    self.beep_phase = -1
                    self.transition('DOUBLE_BEEP')
                    return

    def update_target(self, now):
        if self.frame is None or self.color is None:
            self.target = None
            return
        fresh = self.detect_color(self.frame, self.color)
        if fresh is not None:
            self.target = fresh
            self.last_target = fresh
            self.last_seen = now
            self.peak_fraction = max(self.peak_fraction, fresh['fraction'])
        elif now-self.last_seen < self.a.lost_grace:
            # Retain the previous target briefly, but never drive toward stale data.
            self.target = None
        else:
            self.target = None
            self.last_target = None

    def start_return(self, reason):
        self.return_reason = reason
        self.reverse = [[-f, -s, -t, duration] for f,s,t,duration in reversed(self.path)]
        self.reverse_index = 0
        self.reverse_remaining = self.reverse[0][3] if self.reverse else 0.0
        self.transition('RETURN')

    def recover(self, reason):
        self.get_logger().warning('Recovery: ' + reason)
        self.transition('RECOVER_LIFT')

    def check_connections(self):
        if not self.a.motion:
            return True
        missing = []
        for name, pub in (('/cmd_vel', self.pub_drive), ('/gripper', self.pub_grip)):
            if pub.get_subscription_count() < 1:
                missing.append(name)
        if missing:
            self.get_logger().error('No ROS subscribers for: ' + ', '.join(missing) + '. Start robot nodes first.')
            return False
        return True

    def tick(self, now, dt):
        if self.calibration_active:
            return
        if self.state in ('STOPPED', 'COMPLETE'):
            self.stop()
            return
        if self.state == 'STARTUP':
            self.stop()
            if now-self.entered < 1.0:
                return
            if not self.a.allow_uncalibrated_motion and self.floor_H is None:
                self.get_logger().error('Motion blocked: floor calibration missing/invalid. Run --calibrate and validate first.')
                self.transition('STOPPED')
                return
            if not self.check_connections():
                return  # Wait for ROS graph discovery instead of stopping permanently.
            self.rgb_off()
            self.grip(self.a.open_pulse)
            if not self.arm_start_pose():
                return
            self.transition('ARM_SETTLE')
            return
        if self.state == 'ARM_SETTLE':
            if now-self.entered >= 2.5:
                self.transition('READ_MISSION')
            return
        if self.state in ('READ_MISSION','SEARCH','ALIGN','LOW_ALIGN','PREPARE','APPROACH') and (self.frame is None or now-self.frame_time > 1.2):
            self.stop()
            if now-self.entered > 5.0 and self.state not in ('READ_MISSION',):
                self.get_logger().error('Camera not fresh; stopping')
                self.transition('STOPPED')
            return
        if self.state == 'READ_MISSION':
            self.read_mission()
            return
        if self.state == 'DOUBLE_BEEP':
            self.stop()
            if self.tick_double_beep(now):
                self.get_logger().info('DOUBLE BEEP COMPLETE: color %s confirmed' % self.color)
                self.transition('WAIT_REMOVE')
            return
        if self.state == 'WAIT_REMOVE':
            # Five full seconds to place the selected cube down; no keyboard input.
            if now-self.entered < self.a.presentation_delay and int(now-self.entered) != int(now-self.entered-dt):
                self.get_logger().info('Place the cube: %.1f seconds remaining' % max(0, self.a.presentation_delay-(now-self.entered)))
            if now-self.entered >= self.a.presentation_delay:
                self.run_started = now
                self.peak_fraction = 0.0
                self.transition('SEARCH_STANCE')
            return
        if self.state == 'SEARCH_STANCE':
            self.stop()
            if self.arm_search_stance():
                self.get_logger().info('SEARCH STANCE: servo 3=%d, servos 4/5=2500; waiting 2 seconds before search' % self.a.search_servo3)
                self.transition('WAIT_SEARCH')
            return
        if self.state == 'WAIT_SEARCH':
            self.stop()
            if now-self.entered >= self.a.search_stance_delay:
                self.transition('SEARCH')
            return
        if now-self.run_started > self.a.mission_timeout:
            self.get_logger().error('Mission timeout')
            self.transition('STOPPED')
            return
        # No image decisions while servo/camera is still moving to its new pose.
        if self.state in ('SEARCH','ALIGN','LOW_ALIGN','APPROACH') and now < self.pose_wait_until:
            self.stop()
            return
        self.update_target(now)
        d = self.target
        if self.state == 'SEARCH':
            # Cube guaranteed in starting camera field: NO blind rotation.
            # Only consecutive new frames may establish a lock.
            self.stop()
            if self.seq == self.vision_last_seq:
                return
            self.vision_last_seq = self.seq
            if d is not None and self.frame is not None:
                if self.last_target is not None:
                    self.search_frames += 1
                else:
                    self.search_frames = 1
                if self.search_frames >= self.a.search_confirm_frames:
                    err = (d['cx']-self.frame.shape[1]/2)/self.frame.shape[1]
                    self.get_logger().info('STATIONARY SEARCH LOCK: area %.2f%%, error %.3f' % (100*d['fraction'],err))
                    self.transition('ALIGN')
            else:
                self.search_frames = 0
            if now-self.entered > self.a.search_timeout:
                self.recover('No plausible cube visible from starting position')
        elif self.state in ('ALIGN','LOW_ALIGN'):
            if self.state == 'LOW_ALIGN' and d is not None and (d['fraction'] >= self.a.pickup_fraction or (d.get('floor') is not None and 0 < d['floor'][1] <= self.a.gripper_reach_cm and abs(d['floor'][0]) <= self.a.pickup_lateral_cm)):
                self.close_lock_at = now
                self.close_lock_floor = d.get('floor')
                self.close_lock_fraction = d['fraction']
                self.transition('PREPARE' if not self.prepared else 'PICKUP')
                return
            if self.state == 'LOW_ALIGN' and d is None and self.close_lock_at and now-self.close_lock_at <= self.a.occlusion_grace_seconds:
                self.get_logger().warning('LOW_ALIGN OCCLUSION: close cube lost under arm; committing to pickup')
                self.transition('COMMIT')
                return
            # A turn is a short pulse, followed by a full stop and time for a new camera frame.
            if now < self.vision_turn_until:
                self.drive(s=self.vision_turn_direction, dt=dt, record=True)
                return
            self.stop()
            if now < self.vision_pause_until:
                return
            if self.seq == self.vision_last_seq or self.frame_time <= self.vision_frame_after:
                return
            self.vision_last_seq = self.seq
            if d is None:
                if now-self.last_seen > self.a.lost_grace:
                    self.transition('SEARCH' if not self.prepared else 'RECOVER_LIFT')
                return
            err = (d['cx']-self.frame.shape[1]/2)/self.frame.shape[1]
            floor = d.get('floor')
            # Use camera image error for heading; calibrated floor coordinates are
            # retained for distance/reach. Grid X=0 may not equal camera optical axis.
            # Observe the response to an actual turn before deciding its direction.
            # Some robot drivers invert angular.z relative to image motion.
            if self.last_turn_error is not None:
                improvement = abs(self.last_turn_error) - abs(err)
                if improvement < -0.012 and abs(err) > self.a.align_tolerance:
                    self.turn_polarity *= -1.0
                    self.get_logger().warning('STRAFE POLARITY REVERSED: error grew %.3f -> %.3f' % (self.last_turn_error,err))
                elif abs(improvement) < .006:
                    self.align_stalled_turns += 1
                else:
                    self.align_stalled_turns = 0
                self.last_turn_error = None
                if self.align_stalled_turns >= 8:
                    self.get_logger().warning('Strafing produced no measurable image correction; retrying from stationary search')
                    self.recover('Strafe response not measurable')
                    return
            if abs(err) <= self.a.align_tolerance:
                if self.aligned_since is None:
                    self.aligned_since = now
                if now-self.aligned_since >= .45 and d['fraction'] >= self.a.acquire_fraction:
                    self.transition('APPROACH')
            else:
                self.aligned_since = None
                speed = self.a.align_turn_speed_low if self.prepared else self.a.align_turn_speed
                self.vision_turn_direction = self.turn_polarity * (-self.a.strafe_speed if err > 0 else self.a.strafe_speed)
                self.last_turn_error = err
                self.last_turn_direction = self.vision_turn_direction
                self.vision_turn_until = now+self.a.vision_turn_seconds
                self.vision_frame_after = now + self.a.vision_turn_seconds
                self.vision_pause_until = self.vision_turn_until+self.a.vision_settle_seconds
                self.get_logger().info('VISION STRAFE: err %.3f, pulse %.2fs, then settle %.2fs' % (err,self.a.vision_turn_seconds,self.a.vision_settle_seconds))
            if now-self.entered > self.a.align_timeout:
                self.recover('Strafe alignment timeout: check wheel direction and speed')
        elif self.state == 'PREPARE':
            # A cube was positively observed close to the gripper BEFORE lowering.
            # Never require the cube to remain visible after the arm blocks the view.
            self.stop()
            if not self.prepared:
                if not self.close_lock_at or now-self.close_lock_at > self.a.occlusion_grace_seconds:
                    self.recover('No recent close-range cube confirmation; refusing blind grab')
                    return
                self.grip(self.a.open_pulse)
                self.get_logger().info('PICKUP ARM: commanding servo 3 to %d; close lock %.2f%%' % (
                    self.a.lower_pulse, 100*self.close_lock_fraction))
                if not self.arm_lower():
                    return
                self.prepared = True
            if now-self.entered >= self.a.arm_lower_settle_seconds:
                self.get_logger().warning('GUARANTEED GRIP ATTEMPT: cube may be occluded; servo3 target=%d' % self.a.lower_pulse)
                self.transition('PICKUP')
        elif self.state == 'APPROACH':
            # The 2300->2100 camera move often occludes a correctly centered
            # target. Preserve the aligned observation and allow a SHORT,
            # time-limited forward approach rather than immediately recovering.
            if d is not None and self.frame is not None:
                err = (d['cx']-self.frame.shape[1]/2)/self.frame.shape[1]
                floor = d.get('floor')
                # Floor homography was calibrated at 2300, NOT 2100. Never use
                # floor coordinates measured at the approach pose for reach.
                near_by_area = (d['fraction'] >= self.a.occlusion_arm_fraction and
                                abs(err) <= self.a.commit_align_tolerance)
                if self.seq != self.approach_last_visible_seq:
                    self.approach_last_visible_seq = self.seq
                    if abs(err) <= self.a.commit_align_tolerance:
                        self.approach_visible_frames += 1
                        self.approach_last_centered = True
                    else:
                        self.approach_visible_frames = 0
                        self.approach_last_centered = False
                if near_by_area and self.approach_visible_frames >= self.a.reach_confirm_frames:
                    self.close_lock_at = now
                    self.close_lock_floor = None
                    self.close_lock_fraction = d['fraction']
                    self.get_logger().warning('APPROACH CLOSE LOCK: area %.2f%%; servo3 will lower to %d' % (
                        100*d['fraction'], self.a.lower_pulse))
                    self.transition('PREPARE')
                    return
                if abs(err) > self.a.align_tolerance * 1.7:
                    self.transition('LOW_ALIGN')
                    return
                self.drive(f=self.a.approach_speed, dt=dt, record=True)
            else:
                # Only commit if the last calibrated ALIGN observation was
                # centered and recent. This is NOT a general blind-search grab.
                entry = self.approach_entry_target
                centered_at_entry = (entry is not None and self.frame is not None and
                                     abs((entry['cx']-self.frame.shape[1]/2)/self.frame.shape[1])
                                     <= self.a.commit_align_tolerance)
                recently_seen = (now - self.last_seen <= self.a.occlusion_grace_seconds)
                if centered_at_entry and recently_seen:
                    if self.approach_occluded_forward < self.a.occluded_forward_seconds:
                        step = min(dt, self.a.occluded_forward_seconds-self.approach_occluded_forward)
                        self.approach_occluded_forward += max(0.0, step)
                        self.drive(f=self.a.occluded_forward_speed, dt=step, record=True)
                        if self.approach_occluded_forward <= step + 0.001:
                            self.get_logger().warning('APPROACH OCCLUSION: centered cube hidden after servo change; bounded forward continuation')
                    else:
                        self.stop()
                        self.close_lock_at = now
                        self.close_lock_floor = None
                        self.close_lock_fraction = entry['fraction']
                        self.get_logger().warning('OCCLUSION PICKUP COMMIT: %.2fs forward at %.3fm/s; attempting physical grip' % (
                            self.approach_occluded_forward,self.a.occluded_forward_speed))
                        self.transition('PREPARE')
                        return
                else:
                    self.stop()
                    if now-self.last_seen > self.a.lost_grace:
                        self.recover('Target lost without recent centered alignment; cannot safely commit')
            if now-self.entered > self.a.approach_timeout:
                self.recover('Approach timeout')
        elif self.state == 'COMMIT':
            # Bounded movement only after close-range target confirmation.
            if not self.close_lock_at or now-self.close_lock_at > self.a.occlusion_grace_seconds:
                self.recover('Close-range lock expired before commit')
                return
            if now-self.entered < self.a.commit_seconds:
                self.drive(f=self.a.commit_speed, dt=dt, record=True)
            else:
                self.stop()
                self.transition('PREPARE' if not self.prepared else 'PICKUP')
        elif self.state == 'PICKUP':
            if not self.prepared:
                self.get_logger().error('PICKUP blocked: servo 3 was never commanded to lower')
                self.recover('Arm not lowered')
                return
            self.pickup_attempted = True
            if self.phase == 0:
                self.phase = 1
                self.phase_at = now
            elif self.phase == 1:
                if now-self.phase_at < self.a.final_creep:
                    self.drive(f=.025, dt=dt, record=True)
                else:
                    self.stop()
                    self.grip_attempt_count += 1
                    self.get_logger().warning('PHYSICAL GRIP ATTEMPT #%d: servo3=%d, closing gripper pulse %d' % (self.grip_attempt_count,self.a.lower_pulse,self.a.close_pulse))
                    self.grip(self.a.close_pulse)
                    self.phase = 2
                    self.phase_at = now
            elif self.phase == 2 and now-self.phase_at < .6:
                # Repeat close command to avoid a missed one-shot ROS message.
                self.grip(self.a.close_pulse)
            elif self.phase == 2 and now-self.phase_at >= 1.0:
                # Grip has closed. First move servos 5 and 4, leaving servo 3
                # in the pickup pose until both joints have settled.
                self.stop()
                try:
                    self.board.setPWMServoPulse(6, 1420, 1000)
                    self.board.setPWMServoPulse(5, 1000, 1000)
                    self.board.setPWMServoPulse(4, 2500, 1000)
                except Exception as exc:
                    self.get_logger().error('Post-grip servo 5/4 move failed: %s' % exc)
                    self.transition('STOPPED')
                    return
                self.get_logger().info('POST-GRIP: servo6=1420; moving servo5=1000 and servo4=2500; servo3 stays at 2000')
                self.phase = 3
                self.phase_at = now
            elif self.phase == 3 and now-self.phase_at >= 1.6:
                # Only now, after grasp and the other two joints, move servo 3.
                self.phase = 4
                if not self.set_servo3(600, duration=1800):
                    return
                self.get_logger().warning('POST-GRIP FINAL JOINT: servo3=600; verify mechanical clearance')
                self.phase_at = now
            elif self.phase == 4 and now-self.phase_at >= 2.3:
                # The successful V7 physical test proved the cube can be hidden
                # from the camera while held. Do not use vision to reject a grasp.
                self.verified = True  # Assumed after close + lift, not sensor-confirmed.
                # Reset consecutive recovery failures after a completed grip
                # cycle. This does NOT prove successful cube acquisition.
                self.retries = 0
                self.total_grip_cycles += 1
                self.get_logger().info('GRIP CYCLE COMPLETE: consecutive retries reset; total cycles %d/%d (not sensor-verified)' % (
                    self.total_grip_cycles, self.a.max_total_grip_cycles))
                self.get_logger().warning('GRASP NOT SENSOR-VERIFIED: grip attempted and lifted; looking ahead for white paper')
                self.transition('PAPER_SEARCH')
        elif self.state == 'PAPER_SEARCH':
            # Servo 3 is at the user-tested post-grip viewing pose 600. White sheet must
            # contrast with floor. Stop rather than drive blind if it cannot be seen.
            self.stop()
            if now-self.entered < self.a.paper_pose_settle_seconds:
                return
            if self.frame is None or now-self.frame_time > .6:
                return
            if self.seq == self.paper_last_seq:
                return
            self.paper_last_seq = self.seq
            paper = self.detect_paper()
            if paper is not None:
                self.paper_seen_frames += 1
                if self.paper_seen_frames >= self.a.paper_confirm_frames:
                    self.get_logger().info('PAPER LOCK: center=(%.0f, %.0f), bottom=%.0f, area=%.1f%%; tracking sheet location' % (paper['cx'], paper['cy'], paper['bottom'], paper['fraction']*100))
                    self.transition('PAPER_APPROACH')
            else:
                self.paper_seen_frames = 0
            if now-self.paper_last_diag >= 2.0:
                self.paper_last_diag = now
                self.get_logger().info('PAPER SEARCH: %s, confirmed frames=%d/%d' % ('white sheet candidate detected' if paper is not None else 'no suitable white rectangle', self.paper_seen_frames, self.a.paper_confirm_frames))
            if now-self.entered >= self.a.paper_search_timeout:
                self.get_logger().error('White paper not identified. Stopping without dropping cube elsewhere.')
                self.transition('STOPPED')
        elif self.state == 'PAPER_APPROACH':
            if self.frame is None or now-self.frame_time > .6:
                self.stop()
                return
            paper = self.detect_paper()
            if paper is None:
                self.stop()
                if not self.paper_lost_since:
                    self.paper_lost_since = now
                if now-self.paper_lost_since > self.a.paper_lost_grace:
                    if self.paper_had_centered_forward and self.paper_forward_time >= self.a.paper_lost_drop_min_forward_seconds:
                        self.get_logger().warning('PAPER OCCLUDED AFTER APPROACH: paper was centered and robot advanced %.2fs; stopping, moving servo3 to search pose, then one-shot release' % self.paper_forward_time)
                        self.transition('PAPER_LOST_DROP')
                    else:
                        self.get_logger().error('Paper lost before sufficient centered approach; holding cube and stopping')
                        self.transition('STOPPED')
                return
            self.paper_lost_since = 0.0
            err = (paper['cx']-self.frame.shape[1]/2)/self.frame.shape[1]
            if now-self.paper_last_diag >= 1.5:
                self.paper_last_diag = now
                self.get_logger().info('PAPER TRACK: center=(%.0f,%.0f), horizontal error=%.3f, near edge=%.1f%% height, forward=%.1fs, strafe=%.1fs' % (paper['cx'],paper['cy'],err,100*paper['bottom']/self.frame.shape[0],self.paper_forward_time,self.paper_strafe_time))
            if self.paper_last_strafe_error is not None:
                if abs(err) > abs(self.paper_last_strafe_error)+.015:
                    self.paper_strafe_polarity *= -1
                    self.get_logger().warning('PAPER STRAFE POLARITY REVERSED')
                self.paper_last_strafe_error = None
            if abs(err) > self.a.paper_align_tolerance:
                self.paper_drop_confirm = 0
                if self.paper_strafe_time >= self.a.paper_max_strafe_seconds:
                    self.get_logger().error('Paper strafe limit reached; stopping')
                    self.transition('STOPPED')
                    return
                self.paper_last_strafe_error = err
                self.paper_strafe_time += dt
                self.drive(s=self.paper_strafe_polarity*(-self.a.strafe_speed if err > 0 else self.a.strafe_speed))
                return
            # Sheet is centered. Stop when its near edge has reached the lower
            # portion of the image, instead of assuming a blind drive distance.
            if paper['bottom'] >= self.frame.shape[0]*self.a.paper_stop_bottom_fraction:
                self.stop()
                self.paper_drop_confirm += 1
                if self.paper_drop_confirm >= self.a.paper_drop_confirm_frames:
                    self.get_logger().info('PAPER DROP POSITION: sheet centered and near image bottom for %d frames; release point is camera-estimated, not gripper-calibrated' % self.paper_drop_confirm)
                    self.transition('PAPER_RELEASE')
                return
            self.paper_drop_confirm = 0
            if self.paper_forward_time >= self.a.paper_max_forward_seconds:
                self.get_logger().error('Paper approach limit reached before visual drop position; stopping')
                self.transition('STOPPED')
                return
            self.paper_had_centered_forward = True
            self.paper_last_good_bottom = paper['bottom']/self.frame.shape[0]
            self.paper_forward_time += dt
            self.drive(f=self.a.paper_forward_speed)
        elif self.state == 'PAPER_LOST_DROP':
            # Only entered after a previously centered sheet and bounded forward
            # movement. Never keep driving while the sheet is invisible.
            self.stop()
            if self.phase != 20:
                self.phase = 20
                self.phase_at = now
                # Keep base rotation centered; raise servo3 back to the
                # cube-search camera pose as requested, with cube still held.
                try:
                    self.board.setPWMServoPulse(6, 1420, 1000)
                except Exception as exc:
                    self.get_logger().error('Servo6 centering failed: %s' % exc)
                    self.transition('STOPPED')
                    return
                if not self.set_servo3(self.a.search_servo3, duration=1600):
                    return
                self.get_logger().warning('PAPER LOST DROP: search pose servo3=%d; waiting for arm to settle before release' % self.a.search_servo3)
                return
            if now-self.phase_at >= 2.2:
                self.get_logger().warning('PAPER LOST DROP: releasing at last visually tracked approach position (not calibrated to gripper)')
                self.transition('PAPER_RELEASE')
        elif self.state == 'PAPER_RELEASE':
            self.stop()
            if now-self.entered < .5:
                return
            if not self.paper_delivery_committed:
                self.paper_delivery_committed = True
                self.get_logger().warning('ONE-SHOT PAPER DELIVERY: opening gripper; grasp not sensor verified')
                self.grip(self.a.open_pulse)
            if now-self.entered >= 1.8:
                self.transition('COMPLETE')
                self.get_logger().info('ONE-SHOT MISSION COMPLETE: cube released over estimated paper position')
        elif self.state == 'RECOVER_LIFT':
            if now-self.entered < .20:
                if not self.arm_home():
                    return
                # Failed approach: no confirmed closure. Raise and return.
                self.grip(self.a.open_pulse)
            if now-self.entered >= 2.5:
                self.start_return('RETRY')
        elif self.state == 'RETURN':
            if self.reverse_index >= len(self.reverse):
                self.stop()
                self.path.clear()
                self.peak_fraction = 0.0
                self.last_target = None
                self.prepared = False
                self.near_frames = 0
                self.phase = 0
                if self.return_reason == 'DELIVER' and self.pickup_attempted:
                    self.transition('DELIVERY_BACKUP')
                elif self.retries < self.a.max_retries:
                    self.retries += 1
                    self.transition('SEARCH_STANCE')
                else:
                    self.transition('STOPPED')
                return
            f, s, t, duration = self.reverse[self.reverse_index]
            self.drive(f, s, t)
            self.reverse_remaining -= dt
            if self.reverse_remaining <= 0:
                self.reverse_index += 1
                if self.reverse_index < len(self.reverse):
                    self.reverse_remaining = self.reverse[self.reverse_index][3]
                else:
                    self.stop()
        elif self.state == 'DELIVERY_BACKUP':
            # Extra retreat after replaying the reverse path, with the cube held.
            # Open-loop distance estimate: speed (m/s) * elapsed seconds.
            # Do NOT record this motion in the return path.
            if not self.delivery_backup_logged:
                self.delivery_backup_logged = True
                self.get_logger().info('DELIVERY BACKUP: %.2f m estimated, %.3f m/s, %.1f s; keep gripper CLOSED' % (
                    self.a.robot_length_m, self.a.delivery_backup_speed, self.a.delivery_backup_seconds))
            if now-self.entered < self.a.delivery_backup_seconds:
                self.drive(f=-self.a.delivery_backup_speed)
            else:
                self.stop()
                self.transition('DELIVER')
        elif self.state == 'DELIVER':
            # Only release after returning AND backing up one estimated body length.
            self.stop()
            if now-self.entered >= 1.0 and now-self.entered < 1.2:
                self.get_logger().info('DELIVERY: opening gripper pulse %d' % self.a.open_pulse)
                self.grip(self.a.open_pulse)
            if now-self.entered >= 2.5:
                self.arm_home()
                self.transition('POST_DELIVERY_LOOK')
                self.get_logger().info('DELIVERY COMPLETE: raised to search pose; looking ahead, NO search rotation')
        elif self.state == 'POST_DELIVERY_LOOK':
            # Inspect only after servo 3 has settled at the calibrated 2300 pose.
            # A distant matching-color cube may indicate that the grasp failed.
            self.stop()
            if now < self.post_inspection_ready_at:
                return
            if (self.frame is not None and self.frame_time >= self.post_inspection_frame_time
                    and now-self.frame_time < 0.6 and self.post_last_seq != self.seq):
                self.post_last_seq = self.seq
                observed = self.detect_color(self.frame, self.color)
                if observed is not None:
                    self.post_seen_frames += 1
                    fraction = observed['fraction']
                    err = abs((observed['cx']-self.frame.shape[1]/2)/self.frame.shape[1])
                    floor = observed.get('floor')
                    # Prefer calibrated distance. Fall back to low image area only
                    # if floor coordinates cannot be computed at this pose.
                    far_by_floor = floor is not None and floor[1] >= self.a.post_far_distance_cm
                    far_by_area = (floor is None and self.a.post_look_fraction <= fraction
                                   <= self.a.post_far_max_fraction)
                    if (far_by_floor or far_by_area) and err <= self.a.post_far_max_offset:
                        self.post_far_frames += 1
                    else:
                        self.post_near_frames += 1
            if now-self.post_inspection_ready_at >= self.a.post_look_seconds and not self.post_inspection_reported:
                self.post_inspection_reported = True
                self.get_logger().info('POST-DELIVERY: target frames=%d distant=%d other=%d retries=%d/%d' % (
                    self.post_seen_frames, self.post_far_frames, self.post_near_frames,
                    self.retries, self.a.max_retries))
                far_confirmed = (self.post_far_frames >= self.a.post_retry_frames and
                                 self.post_far_frames > self.post_near_frames)
                if far_confirmed and self.retries < self.a.max_retries and self.total_grip_cycles < self.a.max_total_grip_cycles:
                    self.retries += 1
                    self.get_logger().warning('POST-DELIVERY: distant %s cube remains; retry %d/%d' % (
                        self.color, self.retries, self.a.max_retries))
                    self.path.clear()
                    self.prepared = False
                    self.verified = False
                    self.pickup_attempted = False
                    self.delivery_backup_logged = False
                    self.near_frames = 0
                    self.phase = 0
                    self.peak_fraction = 0.0
                    self.last_target = None
                    self.last_seen = 0.0
                    self.transition('SEARCH_STANCE')
                else:
                    if far_confirmed:
                        self.get_logger().warning('POST-DELIVERY: distant cube remains; consecutive retry or total grip-cycle limit reached')
                    elif self.post_seen_frames:
                        self.get_logger().info('POST-DELIVERY: color seen, but distant failed pickup not confirmed')
                    else:
                        self.get_logger().info('POST-DELIVERY: selected cube not consistently visible')
                    self.transition('COMPLETE')
                    self.get_logger().info('MISSION FINISHED: return/delivery position estimated; grasp not sensor-confirmed')

    def render(self):
        frame = self.frame.copy()
        h, w = frame.shape[:2]
        if self.state in ('READ_MISSION', 'ARM_SETTLE'):
            cv2.rectangle(frame, (int(w*.25), int(h*.20)), (int(w*.75), int(h*.80)), (255,255,0), 2)
            cv2.putText(frame, 'SHOW ONE COLOR CUBE HERE', (10, h-38), cv2.FONT_HERSHEY_SIMPLEX, .55, (255,255,0), 2)
        else:
            cv2.rectangle(frame, (int(w*(.5-self.a.align_tolerance)), int(h*.20)),
                          (int(w*(.5+self.a.align_tolerance)), h-3), (0,255,255), 2)
        if self.floor_H is not None and self.last_servo3 == self.calibration_pose and (w,h)==self.calibration_size:
            inv = np.linalg.inv(self.floor_H)
            for yy in range(10,81,5):
                pts = np.array([[[-20.,float(yy)]],[[20.,float(yy)]]],dtype=np.float32)
                pix=cv2.perspectiveTransform(pts,inv).reshape(-1,2)
                if np.isfinite(pix).all():
                    cv2.line(frame,tuple(pix[0].astype(int)),tuple(pix[1].astype(int)),(160,120,40),1)
            for xx in range(-20,21,5):
                pts=np.array([[[float(xx),10.]],[[float(xx),80.]]],dtype=np.float32)
                pix=cv2.perspectiveTransform(pts,inv).reshape(-1,2)
                if np.isfinite(pix).all():
                    cv2.line(frame,tuple(pix[0].astype(int)),tuple(pix[1].astype(int)),(160,120,40),1)
        if self.calibration_active:
            for i,(px,py) in enumerate(self.calibration_pixels):
                cv2.circle(frame,(px,py),4,(0,255,255),-1)
                cv2.putText(frame,str(i+1),(px+4,py-4),cv2.FONT_HERSHEY_SIMPLEX,.4,(0,255,255),1)
            cv2.putText(frame,'CALIBRATION: click 25 marks near row first; S save; U undo', (8,50),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,255,255),1)
        if self.target:
            d = self.target
            cv2.rectangle(frame, (d['x'], d['y']), (d['x']+d['w'],d['y']+d['h']), (0,255,0), 2)
            pt=(int(d['cx']),int(d['y']+d['h']))
            cv2.circle(frame,pt,5,(0,0,255),-1)
            if d.get('floor') is not None:
                x,y=d['floor']
                cv2.putText(frame,'FLOOR X=%+.1fcm Y=%.1fcm'%(x,y),(8,75),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,255,255),2)
        cv2.putText(frame, '%s | %s | %s' % (self.state, self.color or 'READ COLOR', 'MOTION' if self.a.motion else 'PREVIEW'),
                    (8, 25), cv2.FONT_HERSHEY_SIMPLEX, .55, (0,255,255), 2)
        cv2.putText(frame, 'CUBE %.1f%% / PICKUP %.1f%% | retries %d/%d' % (100*(self.target['fraction'] if self.target else 0.0), 100*self.a.pickup_fraction, self.retries, self.a.max_retries),
                    (8, h-12), cv2.FONT_HERSHEY_SIMPLEX, .48, (255,255,255), 2)
        return frame

    def run(self):
        window = 'MasterPi Visual Mission - Q to quit'
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window,self.calibration_click)
        try:
            while rclpy.ok():
                rclpy.spin_once(self, timeout_sec=.04)
                now = time.monotonic()
                if now-self.last_tick >= .1:
                    self.tick(now, min(now-self.last_tick,.2))
                    self.last_tick = now
                if self.frame is not None:
                    cv2.imshow(window, self.render())
                if now-self.last_percent_report >= 1.0 and self.state in ('SEARCH','ALIGN','PREPARE','APPROACH','LOW_ALIGN','PICKUP'):
                    self.last_percent_report = now
                    self.get_logger().info('CUBE AREA: %.2f%% | pickup at %.1f%% | state=%s' % (
                        100*(self.target['fraction'] if self.target else 0.0), 100*self.a.pickup_fraction, self.state))
                if now-self.last_report > 3.0:
                    self.last_report = now
                    if self.camera_intervals:
                        avg = sum(self.camera_intervals)/len(self.camera_intervals)
                        self.get_logger().info('CAMERA: observed %.1f FPS, avg interval %.3fs, latest frame age %.3fs' % (1/avg if avg else 0, avg, now-self.frame_time))
                    self.get_logger().info('DIAG state=%s color=%s target=%s cmd=%s drive_sub=%d arm_sub=%d grip_sub=%d image_age=%.2f' % (
                        self.state, self.color, '%.3f' % self.target['fraction'] if self.target else 'none',
                        self.last_drive, self.pub_drive.get_subscription_count(), 0,
                        self.pub_grip.get_subscription_count(), now-self.frame_time if self.frame_time else -1))
                key=cv2.waitKey(1) & 0xff
                if self.calibration_active and key in (ord('u'),ord('U')) and self.calibration_pixels:
                    self.calibration_pixels.pop()
                if self.calibration_active and key in (ord('s'),ord('S')):
                    self.save_calibration()
                if key in (ord('q'),ord('Q')):
                    break
        finally:
            self.set_buzzer(False)
            if rclpy.ok():
                for _ in range(4):
                    try:
                        self.stop()
                    except Exception:
                        break
                    time.sleep(.04)
            cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--motion', action='store_true')
    p.add_argument('--read-fraction', type=float, default=.035, help='Minimum frame fraction of color in center to read mission')
    p.add_argument('--presentation-delay', type=float, default=5.0)
    p.add_argument('--min-fraction', type=float, default=.001)
    p.add_argument('--max-target-fraction', type=float, default=.45, help='Reject enormous color blobs, such as walls')
    p.add_argument('--pickup-fraction', type=float, default=.10, help='10%% starting point based on prior 12.88%% near-gripper test')
    p.add_argument('--align-tolerance', type=float, default=.12)
    p.add_argument('--close-align-tolerance', type=float, default=.16)
    p.add_argument('--lower-pulse', type=int, default=2000, choices=[2000], help='Pickup servo3 exactly 2000; verify clearance first')
    p.add_argument('--home-pulse', type=int, default=2500)
    p.add_argument('--search-pulse', type=int, default=2500)
    p.add_argument('--start-servo3', type=int, default=2500, help='Requested 2400+300=2700 exceeds proven 2000..2500 guard; safely capped at 2500')
    p.add_argument('--search-servo3', type=int, default=2300, choices=[2300], help='SEARCH servo 3 = 2300 (100 lower than V26)')
    p.add_argument('--align-servo3', type=int, default=2300, choices=[2300], help='ALIGN servo 3 = 2300; matches existing floor calibration')
    p.add_argument('--approach-servo3', type=int, default=2100, choices=[2100], help='APPROACH servo 3 = 2100')
    p.add_argument('--calibration', default='masterpi_floor_calibration.json', help='Measured grid pixel/floor correspondences')
    p.add_argument('--calibrate', action='store_true', help='Stationary click-to-calibrate mode; never drives or moves servos')
    p.add_argument('--allow-uncalibrated-motion', action='store_true', help='Explicitly use legacy area-based motion without calibrated floor map')
    p.add_argument('--grid-near-cm', type=float, default=20.0, help='RULER-MEASURED distance from chassis center to paper near edge; change if different')
    p.add_argument('--max-calibration-error-cm', type=float, default=3.0)
    p.add_argument('--floor-align-tolerance', type=float, default=.10)
    p.add_argument('--reach-margin-cm', type=float, default=1.5, help='Estimated reach margin (cm); tune against measured contact point')
    p.add_argument('--reach-confirm-frames', type=int, default=2, help='Distinct calibrated near frames required before lowering arm')
    p.add_argument('--pickup-lateral-cm', type=float, default=5.0)
    p.add_argument('--occlusion-arm-fraction', type=float, default=.035, help='Fallback image fraction when calibrated floor position unavailable')
    p.add_argument('--occlusion-grace-seconds', type=float, default=5.0)
    p.add_argument('--arm-lower-settle-seconds', type=float, default=1.8)
    p.add_argument('--approach-speed', type=float, default=.03, help='Conservative forward speed, m/s')
    p.add_argument('--gripper-reach-cm', type=float, default=18.0, help='MUST measure chassis center to gripper contact point at servo3=2000; default 18 is UNVERIFIED')
    p.add_argument('--vision-turn-seconds', type=float, default=.25, help='Short alignment turn pulse; tune carefully on floor')
    p.add_argument('--vision-settle-seconds', type=float, default=.30, help='Stop and wait for fresh camera image after turn')
    p.add_argument('--search-confirm-frames', type=int, default=4)
    p.add_argument('--target-min-bottom-fraction', type=float, default=.35, help='Reject high wall patches; cube should appear lower in image')
    p.add_argument('--search-half-sweep-rad', type=float, default=.22, help='Estimated yaw-command integration bound, not measured angle')
    p.add_argument('--search-edge-pause', type=float, default=.35)
    p.add_argument('--search-memory-seconds', type=float, default=.8)
    p.add_argument('--search-track-turn-speed', type=float, default=.065)
    p.add_argument('--post-far-max-fraction', type=float, default=.035, help='At most 3.5%% image area treated as distant')
    p.add_argument('--post-far-max-offset', type=float, default=.35)
    p.add_argument('--post-retry-frames', type=int, default=5)
    p.add_argument('--search-turn-speed', type=float, default=.09, help='Rotation speed during SEARCH; previous .065 may not move the wheels')
    p.add_argument('--align-turn-speed', type=float, default=.10)
    p.add_argument('--align-turn-speed-low', type=float, default=.09)
    p.add_argument('--search-stance-delay', type=float, default=2.0)
    p.add_argument('--acquire-fraction', type=float, default=.003, help='Minimum 0.3%% frame area to initiate alignment')
    p.add_argument('--open-pulse', type=int, default=2000)
    p.add_argument('--close-pulse', type=int, default=1500)
    p.add_argument('--robot-length-m', type=float, default=0.02, help='Extra delivery retreat in meters after reverse path; default 2 cm (open-loop estimate)')
    p.add_argument('--delivery-backup-speed', type=float, default=0.025, help='Slow reverse m/s during delivery placement')
    p.add_argument('--commit-fraction', type=float, default=.06, help='6%% area to arm a bounded pickup commitment')
    p.add_argument('--commit-align-tolerance', type=float, default=.14)
    p.add_argument('--commit-memory-seconds', type=float, default=1.2)
    p.add_argument('--commit-seconds', type=float, default=.35, help='Bounded forward movement after close target lost')
    p.add_argument('--commit-speed', type=float, default=.012)
    p.add_argument('--post-look-seconds', type=float, default=3.0)
    p.add_argument('--post-pose-settle-seconds', type=float, default=1.5, help='Wait after servo 3 moves to calibrated inspection angle')
    p.add_argument('--post-far-distance-cm', type=float, default=28.0, help='Minimum calibrated forward distance for suspected missed cube')
    p.add_argument('--post-look-fraction', type=float, default=.003)
    p.add_argument('--final-creep', type=float, default=0.4, help='Bounded final creep at 0.025 m/s, about 1 cm ideal travel; check clearance')
    p.add_argument('--occluded-forward-seconds', type=float, default=0.9,
                   help='Bounded forward time after a recently centered cube becomes hidden at approach pose')
    p.add_argument('--occluded-forward-speed', type=float, default=0.025,
                   help='Slow forward speed during occlusion, m/s; default estimates 2.25 cm')
    p.add_argument('--max-total-grip-cycles', type=int, default=8,
                   help='Hard cap on completed pickup cycles even when consecutive retries reset')
    p.add_argument('--lost-grace', type=float, default=1.5)
    p.add_argument('--search-timeout', type=float, default=25.0)
    p.add_argument('--align-timeout', type=float, default=20.0)
    p.add_argument('--approach-timeout', type=float, default=25.0)
    p.add_argument('--mission-timeout', type=float, default=240.0)
    p.add_argument('--strafe-speed', type=float, default=.025, help='Lateral alignment speed m/s')
    p.add_argument('--paper-min-brightness', type=int, default=170)
    p.add_argument('--paper-max-saturation', type=int, default=65)
    p.add_argument('--paper-min-fraction', type=float, default=.025)
    p.add_argument('--paper-max-fraction', type=float, default=.75)
    p.add_argument('--paper-confirm-frames', type=int, default=4)
    p.add_argument('--paper-pose-settle-seconds', type=float, default=1.5)
    p.add_argument('--paper-search-timeout', type=float, default=12.0)
    p.add_argument('--paper-lost-grace', type=float, default=1.5)
    p.add_argument('--paper-lost-drop-min-forward-seconds', type=float, default=0.6, help='Require this much centered forward paper approach before loss triggers search-pose drop')
    p.add_argument('--paper-align-tolerance', type=float, default=.12)
    p.add_argument('--paper-drop-confirm-frames', type=int, default=3, help='Consecutive centered paper frames at visual drop threshold')
    p.add_argument('--paper-stop-bottom-fraction', type=float, default=.90)
    p.add_argument('--paper-forward-speed', type=float, default=.025)
    p.add_argument('--paper-max-forward-seconds', type=float, default=9.0)
    p.add_argument('--paper-max-strafe-seconds', type=float, default=6.0)
    p.add_argument('--max-retries', type=int, default=2)
    a = p.parse_args()
    if not (0.3 <= a.paper_lost_drop_min_forward_seconds <= 3.0):
        p.error('Paper lost-drop minimum forward time outside guarded range')
    if not (.01 <= a.strafe_speed <= .035 and .01 <= a.paper_forward_speed <= .035 and
            .75 <= a.paper_stop_bottom_fraction <= .98 and 2 <= a.paper_confirm_frames <= 10 and 2 <= a.paper_drop_confirm_frames <= 8):
        p.error('Paper approach/strafe settings outside guarded ranges')
    if not (0.1 <= a.occluded_forward_seconds <= 1.2 and
            0.005 <= a.occluded_forward_speed <= 0.03 and
            1 <= a.max_total_grip_cycles <= 20):
        p.error('Occluded approach or total grip-cycle limits outside bounds')
    if not (1.0 <= a.post_pose_settle_seconds <= 5.0 and 20.0 <= a.post_far_distance_cm <= 100.0):
        p.error('Post-delivery inspection settings outside bounds')
    if not (1 <= a.reach_confirm_frames <= 6 and 0 <= a.reach_margin_cm <= 3 and 8 <= a.gripper_reach_cm <= 35):
        p.error('Pickup reach configuration outside safe bounds')
    if not (.05 <= a.vision_turn_seconds <= .25 and .25 <= a.vision_settle_seconds <= 1.5 and 2 <= a.search_confirm_frames <= 12 and .15 <= a.target_min_bottom_fraction <= .65):
        p.error('Vision synchronization settings outside safe bounds')
    if not (2000 <= a.search_servo3 <= 2500 and 2000 <= a.start_servo3 <= 2500 and .08 <= a.search_half_sweep_rad <= .45 and .02 <= a.post_far_max_fraction <= .08 and 2 <= a.post_retry_frames <= 30):
        p.error('Startup/search or post-delivery settings outside allowed bounds')
    if not (.03 <= a.commit_fraction < a.pickup_fraction and 0 <= a.commit_seconds <= .7 and 0 <= a.commit_speed <= .02):
        p.error('Commit parameters outside guarded ranges')
    if not (0.01 <= a.robot_length_m <= 0.30 and 0.010 <= a.delivery_backup_speed <= 0.035):
        p.error('robot-length-m must be 0.01..0.30 and delivery-backup-speed 0.010..0.035')
    a.delivery_backup_seconds = a.robot_length_m / a.delivery_backup_speed
    if a.delivery_backup_seconds > 15:
        p.error('delivery backup would exceed 15 seconds; adjust settings')
    if not (0.01 < a.pickup_fraction < a.max_target_fraction < 1.0):
        p.error('Need 0.01 < pickup-fraction < max-target-fraction < 1.0')
    if not (.038 <= a.search_track_turn_speed <= .10):
        p.error('Search tracking speed outside bounds')
    if not (0.065 <= a.search_turn_speed <= 0.10 and 0.065 <= a.align_turn_speed <= 0.10 and 0.038 <= a.align_turn_speed_low <= 0.10):
        p.error('Turn speeds outside tested command bounds')
    if a.search_stance_delay < 1.0:
        p.error('search-stance-delay must be at least 1 second')
    if a.lower_pulse != 2000:
        p.error('Version 22 pickup servo 3 must be 2000')
    if not 2300 <= a.home_pulse <= 2500:
        p.error('home-pulse must be 2300..2500')
    if not (.015 <= a.approach_speed <= .035 and .03 <= a.occlusion_arm_fraction <= .10 and 2.0 <= a.occlusion_grace_seconds <= 8.0 and 1.0 <= a.arm_lower_settle_seconds <= 4.0 and 0 <= a.reach_margin_cm <= 8 and 1 <= a.pickup_lateral_cm <= 10):
        p.error('Pickup/approach settings outside safe bounds')
    if not 0 <= a.final_creep <= .8:
        p.error('final-creep must be 0..0.8 seconds (max ~2cm ideal travel)')
    if a.calibrate and a.motion:
        p.error('--calibrate and --motion cannot be combined')
    rclpy.init()
    node = Mission(a)
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            try:
                node.stop()
                node.set_buzzer(False)
            except Exception:
                pass
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
