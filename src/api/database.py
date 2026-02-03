"""
Database Module
Handles database operations for the API layer.
"""
from typing import List, Dict, Optional
from monitor import Logger


class Database:
    """
    Database interface for the API.
    Wraps the Logger class with API-specific methods.
    """
    
    def __init__(self, db_path: str = "logs/network_monitor.db"):
        """Initialize database connection."""
        self.logger = Logger(db_path)
    
    def get_all_devices(self) -> List[Dict]:
        """Get all devices with their latest status."""
        return self.logger.get_all_devices_latest_status()
    
    def get_device_details(self, ip_address: str) -> Optional[Dict]:
        """Get detailed information about a specific device."""
        devices = self.logger.get_all_devices_latest_status()
        for device in devices:
            if device['ip_address'] == ip_address:
                return device
        return None
    
    def get_device_history(self, ip_address: str, hours: int = 24) -> List[Dict]:
        """Get status history for a device."""
        return self.logger.get_device_history(ip_address, hours)
    
    def get_device_stats(self, ip_address: str, hours: int = 24) -> Dict:
        """Get uptime statistics for a device."""
        return self.logger.get_uptime_stats(ip_address, hours)
    
    def get_recent_events(self, limit: int = 50) -> List[Dict]:
        """Get recent status change events."""
        return self.logger.get_recent_events(limit)
    
    def add_device(self, ip_address: str, name: str, device_type: str = "unknown"):
        """Add a new device to monitor."""
        self.logger.add_device(ip_address, name, device_type)
    
    def log_status(self, ip_address: str, status: str, response_time: Optional[float] = None):
        """Log a device status check."""
        self.logger.log_status(ip_address, status, response_time)
    
    def log_event(self, ip_address: str, event_type: str, 
                  old_status: Optional[str] = None, new_status: Optional[str] = None):
        """Log a device event."""
        self.logger.log_event(ip_address, event_type, old_status, new_status)