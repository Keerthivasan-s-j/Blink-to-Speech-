# SOS Emergency Alert System
import winsound
import os
import threading
import time
from morse_log import log

class AlertSystem:
    def __init__(self):
        self.sos_triggered = False
        self.sos_count = 0
        self.alert_frequency = 1000  # Hz
        self.alert_duration = 200    # ms
        self.sos_active = False      # True while SOS is running
        self.sos_thread = None       # Thread for continuous alarm
        self.continuous_alarm = False  # Stop signal for alarm thread
        
        # SOS settings
        self.alarm_patterns = {
            'sos': {'freq': 1000, 'short': 200, 'long': 600},      # Classic SOS
            'emergency': {'freq': 1200, 'short': 150, 'long': 450}, # High-pitched emergency
            'warning': {'freq': 800, 'short': 250, 'long': 750}     # Low warning tone
        }
        self.current_pattern = 'sos'

    def trigger_sos_alarm(self):
        """Trigger SOS alarm with sound - single instance"""
        if self.sos_active:
            return False  # Already running
            
        self.sos_triggered = True
        self.sos_count += 1
        self.sos_active = True
        
        try:
            log(f"🚨 SOS ALARM TRIGGERED! Count: {self.sos_count}")
            self._play_alarm_pattern()
            return True
        except Exception as e:
            log(f"Alert system error: {str(e)}")
            self.sos_active = False
            return False

    def trigger_continuous_sos(self):
        """Trigger continuous SOS alarm in background thread"""
        if self.sos_active:
            return False  # Already running
            
        self.sos_triggered = True
        self.sos_count += 1
        self.sos_active = True
        self.continuous_alarm = True
        
        # Start alarm in background thread
        self.sos_thread = threading.Thread(target=self._continuous_alarm_loop, daemon=True)
        self.sos_thread.start()
        
        log(f"🚨 CONTINUOUS SOS ALARM STARTED! Count: {self.sos_count}")
        return True

    def _continuous_alarm_loop(self):
        """Run continuous SOS alarm until stopped"""
        try:
            while self.continuous_alarm:
                self._play_alarm_pattern()
                time.sleep(0.5)  # Pause between patterns
        except Exception as e:
            log(f"Continuous alarm error: {str(e)}")
        finally:
            self.sos_active = False

    def _play_alarm_pattern(self):
        """Play the current alarm pattern"""
        pattern = self.alarm_patterns.get(self.current_pattern, self.alarm_patterns['sos'])
        freq = pattern['freq']
        short = pattern['short']
        long = pattern['long']
        
        try:
            # SOS pattern: 3 short, 3 long, 3 short
            # Short beep
            for _ in range(3):
                winsound.Beep(freq, short)
                time.sleep(0.1)
            
            time.sleep(0.2)
            
            # Long beep
            for _ in range(3):
                winsound.Beep(freq, long)
                time.sleep(0.1)
            
            time.sleep(0.2)
            
            # Short beep
            for _ in range(3):
                winsound.Beep(freq, short)
                time.sleep(0.1)
        except Exception as e:
            log(f"Error playing alarm pattern: {str(e)}")

    def stop_sos_alarm(self):
        """Stop the SOS alarm"""
        self.continuous_alarm = False
        self.sos_active = False
        
        if self.sos_thread and self.sos_thread.is_alive():
            self.sos_thread.join(timeout=1)
        
        log("🔇 SOS Alarm stopped")
        return True

    def trigger_notification(self, message="Notification", alert_type='info'):
        """Trigger a notification beep with different types"""
        alert_types = {
            'info': (800, 100),
            'warning': (1000, 150),
            'critical': (1200, 200)
        }
        
        freq, duration = alert_types.get(alert_type, alert_types['info'])
        
        try:
            winsound.Beep(freq, duration)
            log(f"[{alert_type.upper()}] {message}")
        except Exception as e:
            log(f"Notification error: {str(e)}")

    def reset_sos_count(self):
        """Reset SOS counter"""
        self.sos_count = 0
        self.sos_triggered = False
        self.stop_sos_alarm()

    def set_alarm_pattern(self, pattern_name):
        """Set alarm pattern: 'sos', 'emergency', 'warning'"""
        if pattern_name in self.alarm_patterns:
            self.current_pattern = pattern_name
            log(f"Alarm pattern set to: {pattern_name}")
            return True
        return False

    def get_sos_status(self):
        """Get current SOS status"""
        return {
            'triggered': self.sos_triggered,
            'active': self.sos_active,
            'count': self.sos_count,
            'pattern': self.current_pattern
        }


# Alternative alert system for Linux (if needed)
class AlertSystemLinux:
    def __init__(self):
        self.sos_triggered = False
        self.sos_count = 0

    def trigger_sos_alarm(self):
        """Trigger SOS alarm using system beep"""
        self.sos_triggered = True
        self.sos_count += 1
        
        try:
            # SOS pattern using system commands
            os.system('beep -f 1000 -l 200 -r 3')
            os.system('beep -f 1000 -l 600 -r 3')
            os.system('beep -f 1000 -l 200 -r 3')
            log(f"SOS ALARM TRIGGERED! Alert count: {self.sos_count}")
            return True
        except Exception as e:
            log(f"Alert system error: {str(e)}")
            return False

    def trigger_notification(self, message="Notification"):
        """Trigger a simple notification beep"""
        try:
            os.system('beep -f 800 -l 100')
            log(f"Notification: {message}")
        except Exception as e:
            log(f"Notification error: {str(e)}")

    def reset_sos_count(self):
        """Reset SOS counter"""
        self.sos_count = 0
        self.sos_triggered = False

    def get_sos_status(self):
        """Get current SOS status"""
        return {
            'triggered': self.sos_triggered,
            'count': self.sos_count
        }
