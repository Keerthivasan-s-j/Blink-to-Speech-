import cv2
import time
from morse_log import log
import numpy as np

class Camera():
    # Constructor...
    def __init__(self):
        self.w = 640  # Frame width
        self.h = 480  # Frame height
        self.fps = 30.0  # Frames per second (increased from 20 for better performance)
        self.cap = None
        self.frame_count = 0
        self.use_dummy = False
        
        print("Camera warming up...")
        
        # Try different camera indices on Windows
        for camera_index in [0, 1, -1]:
            try:
                self.cap = cv2.VideoCapture(camera_index)
                
                if self.cap.isOpened():
                    # Test if camera can grab a frame
                    ret, test_frame = self.cap.read()
                    if ret and test_frame is not None:
                        print(f"✓ Camera found at index {camera_index}")
                        log(f"Camera initialized at index {camera_index}")
                        self.frame = test_frame
                        return
                    else:
                        self.cap.release()
                        print(f"✗ Camera index {camera_index} failed to grab frame")
            except Exception as e:
                print(f"✗ Error trying camera index {camera_index}: {str(e)}")
                if self.cap:
                    self.cap.release()
        
        # If no real camera found, use dummy frames
        print("⚠ No camera available - using test/dummy frames")
        print("  Camera placeholder ready. Blink detection will use dummy data.")
        self.use_dummy = True
        self.cap = None
        self.frame = self.generate_dummy_frame()
        log("Camera switched to dummy mode - no camera detected")

    def generate_dummy_frame(self):
        """Generate a test frame with placeholder content"""
        dummy = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        # Add a simple gradient background
        for y in range(self.h):
            dummy[y, :] = [30 + y // 3, 41 + y // 3, 59 + y // 3]
        
        # Add text
        cv2.putText(dummy, "Test Frame - Camera Not Available", (50, 240),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(dummy, "Check camera connection or permissions", (40, 280),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 165, 0), 1)
        
        # Add a circle to simulate a face
        cv2.circle(dummy, (320, 200), 80, (0, 100, 200), 3)
        cv2.circle(dummy, (280, 180), 15, (255, 255, 0), -1)  # Left eye
        cv2.circle(dummy, (360, 180), 15, (255, 255, 0), -1)  # Right eye
        
        return dummy

    # Frame generation for Browser streaming
    def get_frame(self):
        """Get frame from camera or generate dummy frame"""
        if self.use_dummy:
            # Return dummy frame with counter
            dummy = self.frame.copy()
            self.frame_count += 1
            cv2.putText(dummy, f"Frame: {self.frame_count}", (10, 450),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            ret, jpeg = cv2.imencode('.jpg', dummy)
            return jpeg.tobytes()
        else:
            try:
                success, image = self.cap.read()
                if success and image is not None:
                    # Flip image horizontally for mirror effect
                    image = cv2.flip(image, 1)
                    ret, jpeg = cv2.imencode('.jpg', image)
                    return jpeg.tobytes()
                else:
                    # If frame grab fails, return dummy
                    print("⚠ Frame grab failed, using dummy")
                    return self.get_frame()
            except Exception as e:
                print(f"⚠ Error grabbing frame: {str(e)}")
                log(f"Frame grab error: {str(e)}")
                return self.get_frame()

    def is_available(self):
        """Check if camera is available"""
        return not self.use_dummy

    def __del__(self):
        try:
            if self.cap is not None:
                self.cap.release()
            cv2.destroyAllWindows()
            print("Camera disabled and all output windows closed")
            log("Camera disabled and all output windows closed")
        except Exception as e:
            log(f"Error closing camera: {str(e)}")
        return ()

