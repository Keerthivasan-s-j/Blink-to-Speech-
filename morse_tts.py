"""
Text-to-Speech (TTS) Module
Provides cross-platform text-to-speech functionality
"""

import threading
from typing import Callable, Optional

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False


class TextToSpeechEngine:
    """Cross-platform Text-to-Speech engine using pyttsx3"""
    
    def __init__(self, rate=200, volume=1.0, voice_index=0):
        """
        Initialize TTS engine
        
        Args:
            rate: Speech rate (default 200 words per minute)
            volume: Volume level (0.0 - 1.0, default 1.0)
            voice_index: Voice index (0=male, 1+=female, depends on system)
        """
        self.available = PYTTSX3_AVAILABLE
        self.is_speaking = False
        self.current_rate = rate
        self.current_volume = volume
        self.current_voice_index = voice_index
        
        if self.available:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', rate)
                self.engine.setProperty('volume', volume)
                self._set_voice(voice_index)
            except Exception as e:
                print(f"TTS Engine initialization error: {e}")
                self.available = False
    
    def _set_voice(self, voice_index):
        """Set voice by index"""
        if not self.available:
            return
        
        try:
            voices = self.engine.getProperty('voices')
            if 0 <= voice_index < len(voices):
                self.engine.setProperty('voice', voices[voice_index].id)
                self.current_voice_index = voice_index
        except Exception as e:
            print(f"Error setting voice: {e}")
    
    def speak(self, text, callback=None, async_mode=True):
        """
        Speak text
        
        Args:
            text (str): Text to speak
            callback (callable): Optional callback when speech ends
            async_mode (bool): If True, run in background thread
            
        Returns:
            bool: Success status
        """
        if not self.available or not text:
            return False
        
        # Always stop any previous speech before starting new speech
        self.stop()
        
        self.is_speaking = True
        
        def _speak():
            try:
                # Create a new pyttsx3 instance for each speech to avoid state issues
                fresh_engine = pyttsx3.init()
                fresh_engine.setProperty('rate', self.current_rate)
                fresh_engine.setProperty('volume', self.current_volume)
                fresh_engine.say(text)
                fresh_engine.runAndWait()
            except Exception as e:
                print(f"TTS speak error: {e}")
            finally:
                self.is_speaking = False
                if callback:
                    callback()
        
        if async_mode:
            thread = threading.Thread(target=_speak, daemon=True)
            thread.start()
        else:
            _speak()
        
        return True
    
    def stop(self):
        """Stop current speech"""
        if self.available:
            try:
                self.engine.stop()
                self.is_speaking = False
            except Exception as e:
                print(f"TTS stop error: {e}")
    
    def set_rate(self, rate):
        """
        Set speech rate
        
        Args:
            rate (int): Rate in WPM (default 200, range typically 50-300)
        """
        self.current_rate = max(50, min(300, rate))
        if self.available:
            try:
                self.engine.setProperty('rate', self.current_rate)
            except Exception as e:
                print(f"Error setting rate: {e}")
    
    def set_volume(self, volume):
        """
        Set volume level
        
        Args:
            volume (float): Volume 0.0-1.0
        """
        self.current_volume = max(0.0, min(1.0, volume))
        if self.available:
            try:
                self.engine.setProperty('volume', self.current_volume)
            except Exception as e:
                print(f"Error setting volume: {e}")
    
    def set_voice(self, voice_index):
        """
        Set voice by index
        
        Args:
            voice_index (int): Voice index (0, 1, 2, ...)
        """
        self._set_voice(voice_index)
    
    def get_voices(self):
        """
        Get list of available voices
        
        Returns:
            list: Voice information dicts
        """
        if not self.available:
            return []
        
        try:
            voices = self.engine.getProperty('voices')
            return [
                {
                    "index": i,
                    "name": voice.name,
                    "id": voice.id,
                    "languages": getattr(voice, 'languages', []),
                    "gender": getattr(voice, 'gender', 'unknown')
                }
                for i, voice in enumerate(voices)
            ]
        except Exception as e:
            print(f"Error getting voices: {e}")
            return []
    
    def get_status(self):
        """
        Get TTS engine status
        
        Returns:
            dict: Status information
        """
        return {
            "available": self.available,
            "is_speaking": self.is_speaking,
            "rate": self.current_rate,
            "volume": self.current_volume,
            "voice_index": self.current_voice_index,
            "voices": self.get_voices()
        }


class SimpleTTS:
    """Simpler wrapper for basic TTS functionality"""
    
    def __init__(self):
        """Initialize simple TTS"""
        self.engine = TextToSpeechEngine()
    
    def speak(self, text):
        """Speak text asynchronously"""
        return self.engine.speak(text, async_mode=True)
    
    def stop(self):
        """Stop speaking"""
        self.engine.stop()
    
    def set_rate(self, rate):
        """Set speech rate (0.5x - 2.0x)"""
        # Convert multiplier to WPM
        wpm = int(200 * rate)
        self.engine.set_rate(wpm)
    
    def is_available(self):
        """Check if TTS is available"""
        return self.engine.available


# Global instance for easy access
tts = SimpleTTS()


if __name__ == "__main__":
    # Test TTS
    engine = TextToSpeechEngine()
    
    print("TTS Status:", engine.get_status())
    
    if engine.available:
        print("\nAvailable voices:")
        for voice in engine.get_voices():
            print(f"  {voice['index']}: {voice['name']}")
        
        print("\nSpeaking test...")
        engine.speak("Hello World. This is the Blink to Speak system.")
        
        print("Changing rate...")
        engine.set_rate(150)
        engine.speak("This is slower speech.", async_mode=False)
        
        engine.set_volume(0.5)
        engine.speak("This is quieter.", async_mode=False)
