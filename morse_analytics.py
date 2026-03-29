"""
Analytics and Statistics Module
Tracks user interactions and provides usage statistics
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter


class AnalyticsEngine:
    """Analytics engine for tracking user interactions and statistics"""
    
    def __init__(self, db_path="blink_to_speak.db"):
        """
        Initialize analytics engine
        
        Args:
            db_path (str): Path to SQLite database
        """
        self.db_path = db_path
        self.session_id = None
        self.session_start = None
        self.characters_typed = 0
        self.gestures_count = 0
        
        self._init_database()
        self._start_new_session()
    
    def _init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    end_time TIMESTAMP,
                    duration_seconds INTEGER,
                    characters_typed INTEGER,
                    gestures_used INTEGER,
                    completion_events INTEGER DEFAULT 0
                )
            ''')
            
            # Character usage
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS character_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    character TEXT,
                    count INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
            ''')
            
            # Gesture log
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS gesture_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    gesture_type TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    duration_ms INTEGER,
                    confidence FLOAT DEFAULT 1.0,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
            ''')
            
            # Typing speed
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS typing_speed (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    chars_per_minute FLOAT,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
            ''')
            
            # Text events
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS text_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    event_type TEXT,
                    text_content TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
            ''')
            
            conn.commit()
    
    def _start_new_session(self):
        """Start a new session"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO sessions (start_time) VALUES (?)', 
                          (datetime.now(),))
            self.session_id = cursor.lastrowid
            self.session_start = datetime.now()
            conn.commit()
    
    def end_session(self):
        """End current session and save statistics"""
        if not self.session_id:
            return
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            duration = (datetime.now() - self.session_start).total_seconds()
            cursor.execute('''
                UPDATE sessions 
                SET end_time = ?, duration_seconds = ?, 
                    characters_typed = ?, gestures_used = ?
                WHERE id = ?
            ''', (datetime.now(), int(duration), 
                  self.characters_typed, self.gestures_count,
                  self.session_id))
            
            conn.commit()
        
        self.session_id = None
        self.session_start = None
        self.characters_typed = 0
        self.gestures_count = 0
    
    def log_character(self, character):
        """
        Log a typed character
        
        Args:
            character (str): Character that was typed
        """
        if not self.session_id:
            self._start_new_session()
        
        self.characters_typed += 1
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Check if character already logged this session
            cursor.execute('''
                SELECT count FROM character_usage 
                WHERE session_id = ? AND character = ?
            ''', (self.session_id, character))
            
            result = cursor.fetchone()
            if result:
                cursor.execute('''
                    UPDATE character_usage 
                    SET count = count + 1
                    WHERE session_id = ? AND character = ?
                ''', (self.session_id, character))
            else:
                cursor.execute('''
                    INSERT INTO character_usage (session_id, character, count)
                    VALUES (?, ?, 1)
                ''', (self.session_id, character))
            
            # Log text event
            cursor.execute('''
                INSERT INTO text_events (session_id, event_type, text_content)
                VALUES (?, ?, ?)
            ''', (self.session_id, 'character_typed', character))
            
            conn.commit()
    
    def log_gesture(self, gesture_type, duration_ms=0, confidence=1.0):
        """
        Log a gesture event
        
        Args:
            gesture_type (str): Type of gesture (e.g., 'BLINK_DOT', 'SOS')
            duration_ms (int): Duration in milliseconds
            confidence (float): Confidence score (0-1)
        """
        if not self.session_id:
            self._start_new_session()
        
        self.gestures_count += 1
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO gesture_log 
                (session_id, gesture_type, duration_ms, confidence)
                VALUES (?, ?, ?, ?)
            ''', (self.session_id, gesture_type, duration_ms, confidence))
            
            conn.commit()
    
    def log_text_event(self, event_type, text_content):
        """
        Log a text processing event
        
        Args:
            event_type (str): Type of event (e.g., 'text_sent', 'morse_converted')
            text_content (str): Associated text content
        """
        if not self.session_id:
            self._start_new_session()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO text_events (session_id, event_type, text_content)
                VALUES (?, ?, ?)
            ''', (self.session_id, event_type, text_content))
            
            if event_type == 'text_sent':
                cursor.execute('''
                    UPDATE sessions SET completion_events = completion_events + 1
                    WHERE id = ?
                ''', (self.session_id,))
            
            conn.commit()
    
    def log_typing_speed(self, chars_per_minute):
        """
        Log typing speed measurement
        
        Args:
            chars_per_minute (float): Characters typed per minute
        """
        if not self.session_id:
            self._start_new_session()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO typing_speed (session_id, chars_per_minute)
                VALUES (?, ?)
            ''', (self.session_id, chars_per_minute))
            
            conn.commit()
    
    def get_session_stats(self, session_id=None):
        """
        Get statistics for a session
        
        Args:
            session_id (int): Session ID (uses current if None)
            
        Returns:
            dict: Session statistics
        """
        sid = session_id or self.session_id
        if not sid:
            return {}
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get session info
            cursor.execute('SELECT * FROM sessions WHERE id = ?', (sid,))
            session = dict(cursor.fetchone() or {})
            
            # Get character frequency
            cursor.execute('''
                SELECT character, count FROM character_usage 
                WHERE session_id = ?
                ORDER BY count DESC
            ''', (sid,))
            character_freq = {row['character']: row['count'] for row in cursor.fetchall()}
            
            # Get gesture frequency
            cursor.execute('''
                SELECT gesture_type, COUNT(*) as count FROM gesture_log
                WHERE session_id = ?
                GROUP BY gesture_type
                ORDER BY count DESC
            ''', (sid,))
            gesture_freq = {row['gesture_type']: row['count'] for row in cursor.fetchall()}
            
            # Get average typing speed
            cursor.execute('''
                SELECT AVG(chars_per_minute) as avg_speed FROM typing_speed
                WHERE session_id = ?
            ''', (sid,))
            speed_result = cursor.fetchone()
            avg_speed = speed_result['avg_speed'] if speed_result else 0
            
            return {
                **session,
                "character_frequency": character_freq,
                "gesture_frequency": gesture_freq,
                "average_typing_speed": avg_speed,
                "total_characters": sum(character_freq.values()),
                "total_gestures": sum(gesture_freq.values())
            }
    
    def get_all_sessions(self, limit=10):
        """
        Get recent sessions
        
        Args:
            limit (int): Number of sessions to return
            
        Returns:
            list: Recent sessions
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM sessions 
                ORDER BY start_time DESC 
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_character_frequency(self, session_id=None):
        """
        Get character frequency for analytics
        
        Args:
            session_id (int): Session ID (all sessions if None)
            
        Returns:
            dict: Character frequency
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if session_id:
                query = '''
                    SELECT character, SUM(count) as total
                    FROM character_usage
                    WHERE session_id = ?
                    GROUP BY character
                    ORDER BY total DESC
                '''
                cursor.execute(query, (session_id,))
            else:
                query = '''
                    SELECT character, SUM(count) as total
                    FROM character_usage
                    GROUP BY character
                    ORDER BY total DESC
                '''
                cursor.execute(query)
            
            return {row[0]: row[1] for row in cursor.fetchall()}
    
    def get_gesture_frequency(self, session_id=None):
        """
        Get gesture frequency for analytics
        
        Args:
            session_id (int): Session ID (all sessions if None)
            
        Returns:
            dict: Gesture frequency
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if session_id:
                query = '''
                    SELECT gesture_type, COUNT(*) as count
                    FROM gesture_log
                    WHERE session_id = ?
                    GROUP BY gesture_type
                    ORDER BY count DESC
                '''
                cursor.execute(query, (session_id,))
            else:
                query = '''
                    SELECT gesture_type, COUNT(*) as count
                    FROM gesture_log
                    GROUP BY gesture_type
                    ORDER BY count DESC
                '''
                cursor.execute(query)
            
            return {row[0]: row[1] for row in cursor.fetchall()}
    
    def get_dashboard_data(self, session_id=None):
        """
        Get comprehensive dashboard data
        
        Args:
            session_id (int): Session ID
            
        Returns:
            dict: Dashboard data for visualization
        """
        sid = session_id or self.session_id
        stats = self.get_session_stats(sid)
        
        if not stats:
            return {}
        
        return {
            "session": {
                "duration_seconds": stats.get('duration_seconds', 0),
                "characters_typed": stats.get('characters_typed', 0),
                "gestures_used": stats.get('gestures_used', 0),
                "completion_events": stats.get('completion_events', 0),
                "start_time": stats.get('start_time', ''),
                "end_time": stats.get('end_time', '')
            },
            "character_frequency": stats.get('character_frequency', {}),
            "gesture_frequency": stats.get('gesture_frequency', {}),
            "average_typing_speed": round(stats.get('average_typing_speed', 0), 2),
            "total_unique_characters": len(stats.get('character_frequency', {})),
            "total_unique_gestures": len(stats.get('gesture_frequency', {}))
        }
    
    def clear_old_sessions(self, days=30):
        """
        Clear sessions older than specified days
        
        Args:
            days (int): Days to keep
            
        Returns:
            int: Number of sessions deleted
        """
        cutoff = datetime.now() - timedelta(days=days)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Get sessions to delete
            cursor.execute('''
                SELECT id FROM sessions 
                WHERE start_time < ? AND id != ?
            ''', (cutoff, self.session_id))
            
            session_ids = [row[0] for row in cursor.fetchall()]
            
            # Delete related records
            if session_ids:
                placeholders = ','.join('?' * len(session_ids))
                cursor.execute(f'DELETE FROM character_usage WHERE session_id IN ({placeholders})', session_ids)
                cursor.execute(f'DELETE FROM gesture_log WHERE session_id IN ({placeholders})', session_ids)
                cursor.execute(f'DELETE FROM typing_speed WHERE session_id IN ({placeholders})', session_ids)
                cursor.execute(f'DELETE FROM text_events WHERE session_id IN ({placeholders})', session_ids)
                cursor.execute(f'DELETE FROM sessions WHERE id IN ({placeholders})', session_ids)
                
                conn.commit()
            
            return len(session_ids)


# Global instance
analytics = AnalyticsEngine()


if __name__ == "__main__":
    # Test analytics
    engine = AnalyticsEngine("test_analytics.db")
    
    # Log some test events
    print("Logging test events...")
    engine.log_character('H')
    engine.log_character('e')
    engine.log_character('l')
    engine.log_character('l')
    engine.log_character('o')
    
    engine.log_gesture('BLINK_DOT', 300, 0.95)
    engine.log_gesture('BLINK_DASH', 600, 0.92)
    
    engine.log_text_event('text_sent', 'Hello')
    
    print("\nGetting session stats...")
    stats = engine.get_session_stats()
    print(json.dumps(stats, indent=2, default=str))
    
    print("\nGetting dashboard data...")
    dashboard = engine.get_dashboard_data()
    print(json.dumps(dashboard, indent=2, default=str))
    
    engine.end_session()
    print("\nSession ended and saved.")
