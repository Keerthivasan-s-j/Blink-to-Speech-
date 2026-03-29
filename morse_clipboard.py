"""
Clipboard and File Operations Module
Handles copying text to clipboard and exporting to files
"""

import os
import json
from datetime import datetime
from pathlib import Path

try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except ImportError:
    PYPERCLIP_AVAILABLE = False


class ClipboardManager:
    """Manages text copying and file export operations"""
    
    def __init__(self, export_dir="exports"):
        """
        Initialize clipboard manager
        
        Args:
            export_dir: Directory to save exported files
        """
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(exist_ok=True)
    
    def copy_to_clipboard(self, text):
        """
        Copy text to system clipboard
        
        Args:
            text (str): Text to copy
            
        Returns:
            dict: {success: bool, message: str}
        """
        if not PYPERCLIP_AVAILABLE:
            return {
                "success": False,
                "message": "pyperclip not installed. Install with: pip install pyperclip"
            }
        
        if not text:
            return {
                "success": False,
                "message": "No text to copy"
            }
        
        try:
            pyperclip.copy(text)
            return {
                "success": True,
                "message": f"Copied {len(text)} characters to clipboard"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Failed to copy: {str(e)}"
            }
    
    def export_text(self, text, filename=None):
        """
        Export text to .txt file
        
        Args:
            text (str): Text to export
            filename (str): Optional filename (default: timestamp-based)
            
        Returns:
            dict: {success: bool, path: str, message: str}
        """
        if not text:
            return {
                "success": False,
                "message": "No text to export"
            }
        
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"blink_to_speak_{timestamp}.txt"
            
            filepath = self.export_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(text)
            
            return {
                "success": True,
                "path": str(filepath),
                "message": f"Exported to {filename}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Export failed: {str(e)}"
            }
    
    def export_csv(self, data, filename=None, headers=None):
        """
        Export data to CSV file
        
        Args:
            data (list): List of dicts or rows
            filename (str): Optional filename
            headers (list): Optional CSV headers
            
        Returns:
            dict: {success: bool, path: str, message: str}
        """
        try:
            import csv
        except ImportError:
            return {
                "success": False,
                "message": "csv module not available"
            }
        
        if not data:
            return {
                "success": False,
                "message": "No data to export"
            }
        
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"analytics_{timestamp}.csv"
            
            filepath = self.export_dir / filename
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                if isinstance(data[0], dict):
                    if not headers:
                        headers = list(data[0].keys())
                    writer = csv.DictWriter(f, fieldnames=headers)
                    writer.writeheader()
                    writer.writerows(data)
                else:
                    writer = csv.writer(f)
                    if headers:
                        writer.writerow(headers)
                    writer.writerows(data)
            
            return {
                "success": True,
                "path": str(filepath),
                "message": f"Exported {len(data)} rows to {filename}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"CSV export failed: {str(e)}"
            }
    
    def export_json(self, data, filename=None, pretty=True):
        """
        Export data to JSON file
        
        Args:
            data (dict/list): Data to export
            filename (str): Optional filename
            pretty (bool): Pretty-print JSON
            
        Returns:
            dict: {success: bool, path: str, message: str}
        """
        if not data:
            return {
                "success": False,
                "message": "No data to export"
            }
        
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"data_{timestamp}.json"
            
            filepath = self.export_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                if pretty:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                else:
                    json.dump(data, f, ensure_ascii=False)
            
            return {
                "success": True,
                "path": str(filepath),
                "message": f"Exported to {filename}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"JSON export failed: {str(e)}"
            }
    
    def get_exports_list(self):
        """
        Get list of exported files
        
        Returns:
            list: List of exported file paths
        """
        try:
            files = list(self.export_dir.glob("*"))
            return {
                "success": True,
                "files": [str(f) for f in sorted(files, reverse=True)],
                "count": len(files)
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Failed to list exports: {str(e)}"
            }


# Global instance for easy access
clipboard = ClipboardManager()


if __name__ == "__main__":
    # Test clipboard operations
    test_text = "Hello, this is a test message from Blink-To-Speak!"
    
    # Test copy
    result = clipboard.copy_to_clipboard(test_text)
    print("Copy result:", result)
    
    # Test text export
    result = clipboard.export_text(test_text)
    print("Export result:", result)
    
    # Test JSON export
    test_data = {
        "session": "test_session",
        "characters": ["H", "e", "l", "l", "o"],
        "timestamp": "2026-03-15T10:30:00"
    }
    result = clipboard.export_json(test_data)
    print("JSON export result:", result)
    
    # List exports
    result = clipboard.get_exports_list()
    print("Exports list:", result)
