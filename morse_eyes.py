# Enhanced Eye Detection and Blink Classification
from scipy.spatial import distance
from imutils import face_utils
import imutils
import dlib
import cv2
from morse_converter import convertMorseToText
from collections import deque
import numpy as np
from morse_log import log
from morse_gaze import GazeTracker
from morse_alert import AlertSystem
from morse_suggestions import SuggestionEngine
try:
    import pyautogui
    pyautogui.FAILSAFE = False  # Disable failsafe to allow movement
    MOUSE_CONTROL_AVAILABLE = True
    print("✓ PyAutoGUI loaded - mouse control enabled")
except ImportError as e:
    MOUSE_CONTROL_AVAILABLE = False
    print(f"⚠ PyAutoGUI import failed: {e} - mouse control disabled")
except Exception as e:
    MOUSE_CONTROL_AVAILABLE = False
    print(f"⚠ PyAutoGUI initialization failed: {e}")

class Detectmorse():

    def __init__(self):
        self.flag = 0
        self.openEye = 0
        self.str = ''
        self.finalString = []
        self.L = []  # Current blink sequence
        self.closed = False
        self.timer = 0
        self.final = ''
        self.pts = deque(maxlen=512)
        self.thresh = 0.25
        
        # Blink timing thresholds (in frames at 30fps)
        # Optimized for paralyzed users - lower thresholds for easier control
        # Converted from 20fps: multiply by 1.5 (30/20)
        self.single_blink_frames = (5, 12)       # 167-400ms - DOT
        self.double_blink_frames = (12, 30)      # 400-1000ms - DASH
        self.long_blink_frames = (30, 60)        # 1-2 seconds - SPACE
        self.extra_long_blink_frames = (60, 300) # 2-10 seconds - DELETE
        
        # Blink history
        self.blink_history = []
        self.last_blink_end = 0
        
        self.detect = dlib.get_frontal_face_detector()
        self.predict = dlib.shape_predictor(
            "shape_predictor_68_face_landmarks.dat")

        (self.lStart, self.lEnd) = face_utils.FACIAL_LANDMARKS_IDXS["left_eye"]
        (self.rStart, self.rEnd) = face_utils.FACIAL_LANDMARKS_IDXS["right_eye"]
        
        # Initialize additional modules
        self.gaze_tracker = GazeTracker()
        self.alert_system = AlertSystem()
        self.suggestions = SuggestionEngine()
        
        # Text building
        self.typed_text = ""
        self.current_suggestions = []
        self.sos_active = False
        
        # Gaze-based suggestion selection
        self.hovered_suggestion = -1
        self.suggestion_hover_frames = 0
        self.suggestion_selection_threshold = 30  # 1.5 seconds at 20fps
        
        # Blink-to-select feature (blink while hovering over word = select)
        self.blink_to_select_enabled = True
        self.last_blink_time = 0
        self.is_blink_active = False  # True during blink
        
        # Eye gaze cursor tracking (for mouse control)
        self.gaze_cursor_x = 320  # Video frame width/2
        self.gaze_cursor_y = 240  # Video frame height/2
        self.screen_width = 1920  # Default - will be auto-detected
        self.screen_height = 1080  # Default - will be auto-detected
        self.gaze_smoothing = 0.2  # REDUCED - Less smoothing = faster response (0-1, lower = snappier)
        self.frame_skip_counter = 0  # Skip frames for speed
        self.frame_skip_rate = 1  # Process every N frames (1 = all frames)
        self.gaze_cursor_control_enabled = False  # Toggle to enable/disable cursor movement via eye gaze (OFF by default)
        
        # SOS EMERGENCY FEATURES
        self.sos_trigger_mode = 'triple_blink'  # Support: 'triple_blink', 'upward_gaze', 'extreme_motion'
        self.triple_blink_history = []  # Track recent blinks
        self.triple_blink_window = 60  # 3 seconds at 20fps
        self.triple_blink_threshold = 3  # Number of blinks to trigger SOS
        self.sos_cooldown_frames = 0  # Cooldown to prevent repeated triggers
        self.sos_cooldown_duration = 120  # 6 seconds cooldown
        self.sos_continuous_mode = False  # Whether SOS alarm should loop
        
        # Auto-detect screen dimensions
        try:
            if MOUSE_CONTROL_AVAILABLE:
                screen_size = pyautogui.size()
                self.screen_width = screen_size[0]
                self.screen_height = screen_size[1]
                print(f"✓ Screen detected: {self.screen_width}x{self.screen_height}")
        except:
            print(f"⚠ Using default screen size: {self.screen_width}x{self.screen_height}")

    def eye_aspect_ratio(self, eye):
        A = distance.euclidean(eye[1], eye[5])
        B = distance.euclidean(eye[2], eye[4])
        C = distance.euclidean(eye[0], eye[3])
        self.ear = (A + B) / (2.0 * C)
        return self.ear

    def classify_blink(self, blink_duration):
        """Classify blink based on duration - optimized for accessibility"""
        try:
            # Order matters: check longest first
            if blink_duration >= self.extra_long_blink_frames[0]:
                log(f"DELETE detected")
                return 'delete'
            elif blink_duration >= self.long_blink_frames[0]:
                log(f"SPACE detected")
                return 'space'
            elif blink_duration >= self.double_blink_frames[0]:
                log(f"DASH detected")
                return 'dash'
            elif blink_duration >= self.single_blink_frames[0]:
                log(f"DOT detected")
                return 'dot'
            return None
        except Exception as e:
            log(f"Error classifying blink: {str(e)}")
            return None

    def detect_sos_gesture(self, blink_type=None, gaze_direction=None):
        """
        Detect SOS emergency gesture based on configured trigger mode
        Trigger modes:
        - 'triple_blink': 3 quick blinks within 3 seconds
        - 'upward_gaze': Eyes looking upward and held for 2 seconds
        - 'extreme_motion': Extreme head/gaze motion (corners)
        """
        if self.sos_cooldown_frames > 0:
            self.sos_cooldown_frames -= 1
            return False
        
        try:
            # Triple blink detection
            if self.sos_trigger_mode == 'triple_blink' and blink_type == 'dot':
                import time as time_module
                current_time = time_module.time()
                self.triple_blink_history.append(current_time)
                
                # Remove old blinks outside the window
                self.triple_blink_history = [
                    t for t in self.triple_blink_history 
                    if current_time - t < self.triple_blink_window / 20  # Convert frames to seconds
                ]
                
                # Check if we have enough blinks
                if len(self.triple_blink_history) >= self.triple_blink_threshold:
                    log("🚨 Triple blink SOS detected!")
                    return True
            
            # TODO: Implement other trigger modes (upward_gaze, extreme_motion)
            
        except Exception as e:
            log(f"Error in SOS gesture detection: {str(e)}")
        
        return False

    def set_sos_trigger_mode(self, mode):
        """Set SOS trigger detection mode"""
        valid_modes = ['triple_blink', 'upward_gaze', 'extreme_motion']
        if mode in valid_modes:
            self.sos_trigger_mode = mode
            log(f"SOS trigger mode set to: {mode}")
            return True
        return False

    def activate_sos_emergency(self, continuous=True):
        """Manually activate SOS emergency alarm"""
        if self.sos_active:
            return False  # Already active
        
        self.sos_active = True
        self.sos_continuous_mode = continuous
        
        if continuous:
            self.alert_system.trigger_continuous_sos()
        else:
            self.alert_system.trigger_sos_alarm()
        
        log(f"🚨 SOS Emergency activated - {'Continuous' if continuous else 'Single'} alarm")
        return True

    def deactivate_sos_emergency(self):
        """Manually deactivate SOS emergency alarm"""
        if not self.sos_active:
            return False
        
        self.sos_active = False
        self.alert_system.stop_sos_alarm()
        self.sos_cooldown_frames = self.sos_cooldown_duration
        
        log("🔇 SOS Emergency deactivated")
        return True

    def get_sos_status(self):
        """Get detailed SOS status"""
        return {
            'active': self.sos_active,
            'continuous': self.sos_continuous_mode,
            'trigger_mode': self.sos_trigger_mode,
            'cooldown': self.sos_cooldown_frames,
            'recent_blinks': len(self.triple_blink_history) if self.sos_trigger_mode == 'triple_blink' else 0
        }

    def process_blink(self, blink_type):
        """Process detected blink - now includes blink-to-select for suggestions"""
        try:
            # CHECK FOR SOS EMERGENCY FIRST
            if self.detect_sos_gesture(blink_type=blink_type):
                self.activate_sos_emergency(continuous=True)
                return  # Don't process normal blink if SOS detected
            
            # Check if user is hovering over a suggestion with cursor
            # If yes and they blink - select that word!
            if self.blink_to_select_enabled and blink_type == 'dot':
                # Quick blink over suggestion = select it
                if self.hovered_suggestion >= 0 and self.hovered_suggestion < len(self.current_suggestions):
                    selected_word = self.current_suggestions[self.hovered_suggestion]
                    self.typed_text += selected_word + " "
                    self.L = []
                    self.update_suggestions()
                    log(f"Selected: '{selected_word}'")
                    self.hovered_suggestion = -1
                    return  # Don't add dot if we selected a word
            
            # Normal blink processing
            if blink_type == 'dot':
                self.L.append('.')
                log("DOT added")
                
            elif blink_type == 'dash':
                self.L.append('-')
                log("DASH added")
                
            elif blink_type == 'space':
                if self.L:
                    morse_code = ''.join(self.L)
                    word = convertMorseToText(morse_code)
                    if word:
                        self.typed_text += word
                        log(f"SPACE: '{morse_code}' → '{word}'")
                    else:
                        log(f"SPACE: Invalid morse '{morse_code}'")
                    self.L = []
                else:
                    self.typed_text += " "
                    log("SPACE added")
                
            elif blink_type == 'delete':
                if self.L:
                    removed = self.L.pop()
                    log(f"DELETE morse '{removed}'")
                else:
                    if self.typed_text:
                        removed_char = self.typed_text[-1]
                        self.typed_text = self.typed_text[:-1]
                        log(f"DELETE char '{removed_char}'")
            
            self.update_suggestions()
        except Exception as e:
            log(f"Error processing blink {blink_type}: {str(e)}")

    def update_suggestions(self):
        """Update word suggestions"""
        if self.L:
            partial = ''.join(self.L)
            char = convertMorseToText(partial)
            self.current_suggestions = self.suggestions.get_suggestions(char if char else '')
        else:
            self.current_suggestions = self.suggestions.get_next_word_suggestions(self.typed_text)

    def move_gaze_cursor_and_mouse(self, gaze_pixel, frame_width, frame_height):
        """Move video cursor and system mouse with HIGH PRECISION"""
        if not gaze_pixel:
            return
        
        try:
            gaze_x, gaze_y = gaze_pixel
            
            # FAST exponential smoothing (0.2 = very responsive)
            self.gaze_cursor_x = int(self.gaze_cursor_x * self.gaze_smoothing + gaze_x * (1 - self.gaze_smoothing))
            self.gaze_cursor_y = int(self.gaze_cursor_y * self.gaze_smoothing + gaze_y * (1 - self.gaze_smoothing))
            
            # Move system mouse with HIGH PRECISION
            if MOUSE_CONTROL_AVAILABLE:
                try:
                    # Convert frame coordinates directly to screen coordinates
                    # Using high-precision float calculation before rounding
                    screen_x = (self.gaze_cursor_x / frame_width) * self.screen_width
                    screen_y = (self.gaze_cursor_y / frame_height) * self.screen_height
                    
                    # Round to integer for mouse movement
                    screen_x = int(round(screen_x))
                    screen_y = int(round(screen_y))
                    
                    # Clamp to screen bounds
                    screen_x = max(0, min(screen_x, self.screen_width - 1))
                    screen_y = max(0, min(screen_y, self.screen_height - 1))
                    
                    # Move mouse INSTANTLY with no pause (0 duration = immediate)
                    pyautogui.moveTo(screen_x, screen_y, duration=0, _pause=False)
                    
                except Exception as e:
                    # Log error only once to avoid spam
                    if not hasattr(self, '_mouse_error_logged'):
                        print(f"⚠ Mouse error: {str(e)}")
                        self._mouse_error_logged = True
        except:
            pass  # Silent fail - don't crash on gaze cursor errors
    
    def draw_gaze_cursor(self, frame):
        """Draw visible gaze cursor on video frame"""
        try:
            x, y = int(self.gaze_cursor_x), int(self.gaze_cursor_y)
            
            # Draw main cursor - large circle
            cv2.circle(frame, (x, y), 12, (0, 255, 255), 3)
            
            # Draw center dot
            cv2.circle(frame, (x, y), 3, (0, 255, 255), -1)
            
            # Draw simple crosshair
            cv2.line(frame, (x - 15, y), (x + 15, y), (0, 255, 255), 2)
            cv2.line(frame, (x, y - 15), (x, y + 15), (0, 255, 255), 2)
        except:
            pass  # Silently skip if drawing fails

    def get_current_state(self):
        """Get current application state for UI display"""
        sos_status = "🚨 ALARM ACTIVE!" if self.sos_active else "Ready"
        current_morse = ''.join(self.L) if self.L else ''
        
        # Calculate gaze selection progress (0-100%)
        gaze_progress = int((self.suggestion_hover_frames / self.suggestion_selection_threshold) * 100)
        gaze_progress = min(gaze_progress, 100)
        
        return {
            'typed_text': self.typed_text or '(no text)',
            'current_morse': current_morse or 'waiting for blinks...',
            'suggestions': self.current_suggestions or [],
            'hovered_suggestion': self.hovered_suggestion,
            'gaze_progress': gaze_progress,
            'sos_status': sos_status
        }

    def clear_text(self):
        """Clear all typed text and morse"""
        self.typed_text = ""
        self.L = []
        self.current_suggestions = []
        log("Text cleared")

    def calculate(self, frame):
        """Main calculation method"""
        import time
        start_time = time.time()
        
        try:
            t1 = time.time()
            decoded = cv2.imdecode(np.frombuffer(frame, np.uint8), -1)
            frame = imutils.resize(decoded, width=640)
            t2 = time.time()
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            t3 = time.time()
            
            subjects = self.detect(gray, 0)
            t4 = time.time()
            
            gaze_pixel = None
            
            if len(subjects) == 0:
                # No face detected
                cv2.putText(frame, "No face detected - position camera to face", (20, 30),
                           cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 0, 255), 2)
            
            for subject in subjects:
                try:
                    shape = self.predict(gray, subject)
                    shape = face_utils.shape_to_np(shape)
                    t5 = time.time()
                    
                    leftEye = shape[self.lStart:self.lEnd]
                    rightEye = shape[self.rStart:self.rEnd]
                    
                    leftEAR = self.eye_aspect_ratio(leftEye)
                    rightEAR = self.eye_aspect_ratio(rightEye)
                    ear = (leftEAR + rightEAR) / 2.0
                    
                    leftEyeHull = cv2.convexHull(leftEye)
                    rightEyeHull = cv2.convexHull(rightEye)
                    cv2.drawContours(frame, [leftEyeHull], -1, (0, 255, 0), 1)
                    cv2.drawContours(frame, [rightEyeHull], -1, (0, 255, 0), 1)
                    
                    if ear < self.thresh:
                        self.flag += 1
                        self.pts.appendleft(self.flag)
                        self.openEye = 0
                    else:
                        if self.flag > 0:
                            blink_type = self.classify_blink(self.flag)
                            if blink_type:
                                self.process_blink(blink_type)
                        
                        self.openEye += 1
                        self.flag = 0
                        self.pts.appendleft(self.flag)
                    
                    # Gaze tracking for cursor movement only
                    try:
                        gaze_pos, gaze_dir, gaze_pixel = self.gaze_tracker.get_gaze_direction(frame, shape)
                        
                        # Move system mouse cursor based on eye gaze (no suggestion detection here)
                        # Let the browser handle suggestion detection via native hover
                    except Exception as e:
                        log(f"Gaze tracking error: {str(e)}")
                        gaze_pos = gaze_dir = gaze_pixel = None
                    
                    # SOS detection - Look UP and hold for 2 seconds
                    try:
                        sos_result = self.gaze_tracker.detect_circular_motion()
                        if sos_result == 1:  # SOS detected
                            if not self.sos_active:
                                print("🚨🚨🚨 SOS SIGNAL ACTIVATED - EMERGENCY ALARM 🚨🚨🚨")
                                self.alert_system.trigger_sos_alarm()
                                self.sos_active = True
                                log("🚨 SOS ALARM TRIGGERED - Emergency signal sent!")
                        elif self.sos_active:
                            # Continue alarm if active
                            pass
                        else:
                            # No SOS
                            self.sos_active = False
                    except Exception as e:
                        log(f"SOS detection error: {str(e)}")
                        self.sos_active = False
                
                except Exception as e:
                    log(f"Error processing face: {str(e)}")
                    continue

            # Draw gaze cursor and move system mouse (only if enabled)
            try:
                if gaze_pixel and self.gaze_cursor_control_enabled:
                    self.move_gaze_cursor_and_mouse(gaze_pixel, frame.shape[1], frame.shape[0])
                    self.draw_gaze_cursor(frame)
            except Exception as e:
                log(f"Error updating gaze cursor: {str(e)}")
            
            # Prepare final text
            self.final = self.typed_text
            if self.L:
                morse_str = ''.join(self.L)
                char = convertMorseToText(morse_str)
                if char:
                    self.final += char
            
            # Draw text on frame
            cv2.putText(frame, "Typed: " + self.typed_text, (10, 30),
                       cv2.FONT_HERSHEY_DUPLEX, 0.7, (52, 152, 219), 2)
            
            current_morse = ''.join(self.L) if self.L else '-'
            cv2.putText(frame, "Morse: " + current_morse, (10, 60),
                       cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 0), 2)
            
            # Show hovering suggestion hint
            if self.hovered_suggestion >= 0 and len(self.current_suggestions) > 0:
                hint = f"👁 {self.current_suggestions[self.hovered_suggestion]} ({self.suggestion_hover_frames}/{self.suggestion_selection_threshold})"
                cv2.putText(frame, hint, (10, 90),
                           cv2.FONT_HERSHEY_DUPLEX, 0.6, (0, 255, 0), 2)
            
            if self.sos_active:
                cv2.putText(frame, "🚨 SOS ACTIVE 🚨", (200, 30),
                           cv2.FONT_HERSHEY_DUPLEX, 1.2, (0, 0, 255), 3)
            
            t6 = time.time()
            ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            t7 = time.time()
            
            # Log timing every 30 frames
            if hasattr(self, '_frame_count'):
                self._frame_count += 1
            else:
                self._frame_count = 1
            
            if self._frame_count % 30 == 0:
                total_ms = (t7 - start_time) * 1000
                decode_ms = (t2 - t1) * 1000
                gray_ms = (t3 - t2) * 1000
                detect_ms = (t4 - t3) * 1000
                predict_ms = (t5 - t4) * 1000
                encode_ms = (t7 - t6) * 1000
                print(f"⏱️ Timing (ms): Total={total_ms:.1f} | Decode={decode_ms:.1f} | Gray={gray_ms:.1f} | Detect={detect_ms:.1f} | Predict={predict_ms:.1f} | Encode={encode_ms:.1f}")
            
            return jpeg, self.L

        except Exception as e:
            log(f"Error in calculate: {str(e)}")
            try:
                ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                return jpeg, self.L
            except:
                # Create a blank frame if encoding fails
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank, "Error processing frame", (150, 240),
                           cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 0, 255), 2)
                ret, jpeg = cv2.imencode('.jpg', blank, [cv2.IMWRITE_JPEG_QUALITY, 75])
                return jpeg, self.L


