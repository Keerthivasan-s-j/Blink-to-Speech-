# Eye Gaze and Position Tracking
import numpy as np
from scipy.spatial import distance
from imutils import face_utils
import dlib
import cv2

class GazeTracker:
    def __init__(self):
        self.detect = dlib.get_frontal_face_detector()
        self.predict = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
        
        (self.lStart, self.lEnd) = face_utils.FACIAL_LANDMARKS_IDXS["left_eye"]
        (self.rStart, self.rEnd) = face_utils.FACIAL_LANDMARKS_IDXS["right_eye"]
        
        # Calibration for gaze range (auto-calibrate during use)
        self.min_gaze_x = 0
        self.max_gaze_x = 640
        self.min_gaze_y = 0
        self.max_gaze_y = 480
        
        # Gaze history for tracking
        self.gaze_history = []
        self.max_history = 10
        self.rotation_tracker = []
        self.rotation_threshold = 30
        
        # SOS gesture tracking
        self.sos_gesture_frames = []
        self.sos_threshold = 40
        self.sos_detected_recently = False
        self.sos_cooldown = 0
        
        # For click detection (blink on hovered word)
        self.last_hovered_word = None
        self.dwell_frame_count = 0

    def get_eye_center(self, eye_landmarks):
        """Calculate center position of eye"""
        x_coords = eye_landmarks[:, 0]
        y_coords = eye_landmarks[:, 1]
        center_x = int(np.mean(x_coords))
        center_y = int(np.mean(y_coords))
        return (center_x, center_y), eye_landmarks

    def get_gaze_direction(self, frame, face_landmarks):
        """
        Determine gaze direction using pupil position with AUTO-CALIBRATION
        Maps eye movement across FULL SCREEN range
        Returns: gaze_position (normalized 0-1), direction_string, pixel_position
        """
        leftEye = face_landmarks[self.lStart:self.lEnd]
        rightEye = face_landmarks[self.rStart:self.rEnd]
        
        # Get pupil position
        left_pupil, left_eye_center = self.detect_pupil_position(frame, leftEye)
        right_pupil, right_eye_center = self.detect_pupil_position(frame, rightEye)
        
        # Average the pupil positions
        avg_x = (left_pupil[0] + right_pupil[0]) / 2
        avg_y = (left_pupil[1] + right_pupil[1]) / 2
        
        # AUTO-CALIBRATION: Track min/max gaze positions to expand range
        # This ensures eye movement maps to FULL SCREEN
        self.min_gaze_x = min(self.min_gaze_x, avg_x - 20)  # Add margin
        self.max_gaze_x = max(self.max_gaze_x, avg_x + 20)
        self.min_gaze_y = min(self.min_gaze_y, avg_y - 20)
        self.max_gaze_y = max(self.max_gaze_y, avg_y + 20)
        
        # Clamp calibration bounds to frame
        self.min_gaze_x = max(0, self.min_gaze_x)
        self.max_gaze_x = min(frame.shape[1], self.max_gaze_x)
        self.min_gaze_y = max(0, self.min_gaze_y)
        self.max_gaze_y = min(frame.shape[0], self.max_gaze_y)
        
        # Map pupil position to 0-1 range using FULL EYE MOVEMENT RANGE
        gaze_range_x = self.max_gaze_x - self.min_gaze_x
        gaze_range_y = self.max_gaze_y - self.min_gaze_y
        
        if gaze_range_x > 10:
            norm_x = (avg_x - self.min_gaze_x) / gaze_range_x
        else:
            norm_x = 0.5
            
        if gaze_range_y > 10:
            norm_y = (avg_y - self.min_gaze_y) / gaze_range_y
        else:
            norm_y = 0.5
        
        # Clamp to [0, 1]
        norm_x = max(0, min(1, norm_x))
        norm_y = max(0, min(1, norm_y))
        
        # Determine direction
        direction = self.get_direction_string(norm_x, norm_y)
        
        # Store for rotation detection
        self.gaze_history.append((avg_x, avg_y))
        if len(self.gaze_history) > self.max_history:
            self.gaze_history.pop(0)
        
        return (norm_x, norm_y), direction, (avg_x, avg_y)
    
    def detect_pupil_position(self, frame, eye_region):
        """Detect pupil position - OPTIMIZED for speed while maintaining precision"""
        try:
            # Always start with eye center (fast fallback)
            eye_center_x = int(np.mean(eye_region[:, 0]))
            eye_center_y = int(np.mean(eye_region[:, 1]))
            
            # Get eye bounds
            x_min = int(eye_region[:, 0].min())
            y_min = int(eye_region[:, 1].min())
            x_max = int(eye_region[:, 0].max())
            y_max = int(eye_region[:, 1].max())
            
            width = x_max - x_min
            height = y_max - y_min
            
            # Skip pupil detection for tiny regions - not worth the processing
            if width < 10 or height < 10:
                return (eye_center_x, eye_center_y), (eye_center_x, eye_center_y)
            
            # Minimal expansion (only 1 pixel)
            x_min = max(0, x_min - 1)
            y_min = max(0, y_min - 1)
            x_max = min(frame.shape[1], x_max + 1)
            y_max = min(frame.shape[0], y_max + 1)
            
            # FAST: Convert to grayscale ONCE
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            eye = gray[y_min:y_max, x_min:x_max]
            
            # FAST: Only process if region has content
            if eye.size < 50:
                return (eye_center_x, eye_center_y), (eye_center_x, eye_center_y)
            
            # FAST: Use simple threshold (dark pupil)
            _, thresh = cv2.threshold(eye, 60, 255, cv2.THRESH_BINARY_INV)
            
            # FAST: Find contours with minimal computation
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            
            # Find dominant pupil
            if contours:
                # Get largest contour quickly
                contour = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(contour)
                
                # Only use if it's reasonably sized (probably the pupil)
                if 10 < area < (width * height / 2):
                    M = cv2.moments(contour)
                    if M['m00'] > 0:
                        px = int(M['m10'] / M['m00']) + x_min
                        py = int(M['m01'] / M['m00']) + y_min
                        
                        # Sanity check - pupil should be within eye bounds
                        if x_min <= px <= x_max and y_min <= py <= y_max:
                            return (px, py), (eye_center_x, eye_center_y)
            
            # Fallback to eye center
            return (eye_center_x, eye_center_y), (eye_center_x, eye_center_y)
            
        except:
            # Ultimate safe fallback
            try:
                eye_center_x = int(np.mean(eye_region[:, 0]))
                eye_center_y = int(np.mean(eye_region[:, 1]))
                return (eye_center_x, eye_center_y), (eye_center_x, eye_center_y)
            except:
                return (320, 240), (320, 240)  # Absolute fallback

    def get_direction_string(self, norm_x, norm_y):
        """Convert normalized coordinates to direction string"""
        if norm_x < 0.35:
            if norm_y < 0.35:
                return "top_left"
            elif norm_y > 0.65:
                return "bottom_left"
            else:
                return "left"
        elif norm_x > 0.65:
            if norm_y < 0.35:
                return "top_right"
            elif norm_y > 0.65:
                return "bottom_right"
            else:
                return "right"
        else:
            if norm_y < 0.35:
                return "up"
            elif norm_y > 0.65:
                return "down"
            else:
                return "center"

    def detect_circular_motion(self):
        """
        Detect SOS gesture: Look UP and hold for 2+ seconds
        Returns 1 if SOS detected, 0 otherwise
        Much easier for paralyzed users than circular motion
        """
        if self.sos_cooldown > 0:
            self.sos_cooldown -= 1
            return 0
        
        if len(self.gaze_history) < 5:
            return 0
        
        # Check if user is looking upward (top 25% of screen)
        recent_gaze = self.gaze_history[-5:]  # Last 5 frames
        upward_count = 0
        
        for x, y in recent_gaze:
            # Normalized y < 0.25 means looking up
            norm_y = y / 480 if y < 480 else 1.0  # Assume 480p height
            if norm_y < 0.25:
                upward_count += 1
        
        # If looking up for all 5 recent frames, track it
        if upward_count >= 4:
            self.sos_gesture_frames.append(1)
        else:
            self.sos_gesture_frames = []  # Reset if not looking up
        
        # If looked up for 2+ seconds (40+ frames)
        if len(self.sos_gesture_frames) >= self.sos_threshold:
            self.sos_gesture_frames = []  # Reset
            self.sos_cooldown = 100  # 5 second cooldown to prevent repeated triggers
            return 1  # SOS detected!
        
        return 0

    def count_rotations(self):
        """Count complete rotations in gaze history"""
        if len(self.gaze_history) < 8:
            return 0
        
        # Check for circular pattern: up -> right -> down -> left -> up
        directions = []
        for x, y in self.gaze_history[-8:]:
            directions.append(self.pixel_to_direction(x, y))
        
        # Simple rotation detection
        rotation_count = 0
        
        # Look for patterns like: up, right, down, left
        patterns = [
            ['up', 'right', 'down', 'left'],
            ['right', 'down', 'left', 'up'],
            ['down', 'left', 'up', 'right'],
            ['left', 'up', 'right', 'down']
        ]
        
        for pattern in patterns:
            match_count = 0
            for i, direction in enumerate(directions):
                if i < len(pattern) and direction == pattern[i]:
                    match_count += 1
            if match_count >= 3:
                rotation_count += 1
        
        return min(rotation_count, 3)

    def pixel_to_direction(self, x, y):
        """Convert pixel coordinates to direction"""
        # Assuming frame is 640x480
        if x < 200:
            return 'left'
        elif x > 440:
            return 'right'
        elif y < 150:
            return 'up'
        elif y > 330:
            return 'down'
        else:
            return 'center'

    def map_gaze_to_suggestion_index(self, norm_x, norm_y, suggestion_count):
        """Map gaze position to suggestion index (0-7)"""
        # Divide screen into 8 regions for 8 suggestions
        if suggestion_count == 0:
            return -1
        
        if norm_y < 0.5:
            if norm_x < 0.25:
                index = 0
            elif norm_x < 0.5:
                index = 1
            elif norm_x < 0.75:
                index = 2
            else:
                index = 3
        else:
            if norm_x < 0.25:
                index = 4
            elif norm_x < 0.5:
                index = 5
            elif norm_x < 0.75:
                index = 6
            else:
                index = 7
        
        return min(index, suggestion_count - 1)

    def reset_rotation_tracker(self):
        """Reset rotation detection"""
        self.gaze_history = []
        self.rotation_tracker = []
        self.sos_gesture_frames = []
        self.sos_cooldown = 0
    
    def detect_suggestion_hover(self, norm_x, norm_y, suggestion_count):
        """
        Detect if user is looking at a suggestion for auto-selection
        Returns (suggested_index, gaze_duration_frames) or (-1, 0) if not looking
        """
        if suggestion_count == 0:
            return -1, 0
        
        # Get the suggestion grid region (bottom 30% of right panel)
        # Divided into 4 columns x 2 rows for 8 suggestions
        if norm_y < 0.7:  # Not in suggestion area
            return -1, 0
        
        # Calculate which button they're looking at
        relative_y = norm_y - 0.7  # 0-0.3 range
        relative_x = norm_x if norm_x <= 1.0 else 1.0  # Clamp to 0-1
        
        # Map to grid position (4 columns, 2 rows max)
        col = int(relative_x * min(4, suggestion_count))
        row = int((relative_y / 0.3) * 2)
        
        index = row * 4 + col
        index = min(index, suggestion_count - 1)
        
        if index >= 0 and index < suggestion_count:
            return index, len(self.gaze_history)
        
        return -1, 0
