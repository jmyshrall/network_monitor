"""
Logger Module
Handles database operations for logging device status and history.
"""
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from contextlib import contextmanager
import os


class Logger:
    """Handles logging of device status to SQLite database."""
    
    def __init__(self, db_path: str = "logs/network_monitor.db"):
        """
        Initialize the logger with database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Create database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Devices table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS devices (
                    ip_address TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    device_type TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Status logs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS status_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ip_address TEXT NOT NULL,
                    status TEXT NOT NULL,
                    response_time REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (ip_address) REFERENCES devices(ip_address)
                )
            """)
            
            # Create indexes for better query performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_logs_ip 
                ON status_logs(ip_address)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_logs_timestamp 
                ON status_logs(timestamp)
            """)
            
            # Events table for tracking status changes
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ip_address TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    old_status TEXT,
                    new_status TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (ip_address) REFERENCES devices(ip_address)
                )
            """)
    
    def add_device(self, ip_address: str, name: str, device_type: str = "unknown"):
        """Add or update a device in the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO devices (ip_address, name, device_type, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(ip_address) DO UPDATE SET
                    name = excluded.name,
                    device_type = excluded.device_type,
                    updated_at = CURRENT_TIMESTAMP
            """, (ip_address, name, device_type))
    
    def log_status(self, ip_address: str, status: str, response_time: Optional[float] = None):
        """Log a device status check."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO status_logs (ip_address, status, response_time)
                VALUES (?, ?, ?)
            """, (ip_address, status, response_time))
    
    def log_event(self, ip_address: str, event_type: str, 
                  old_status: Optional[str] = None, new_status: Optional[str] = None):
        """Log a device event (e.g., status change)."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO events (ip_address, event_type, old_status, new_status)
                VALUES (?, ?, ?, ?)
            """, (ip_address, event_type, old_status, new_status))
    
    def get_device_history(self, ip_address: str, hours: int = 24) -> List[Dict]:
        """
        Get status history for a device.
        
        Args:
            ip_address: IP address of the device
            hours: Number of hours of history to retrieve
            
        Returns:
            List of status log entries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            since = datetime.now() - timedelta(hours=hours)
            
            cursor.execute("""
                SELECT * FROM status_logs
                WHERE ip_address = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            """, (ip_address, since))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_devices_latest_status(self) -> List[Dict]:
        """Get the latest status for all devices."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    d.ip_address,
                    d.name,
                    d.device_type,
                    sl.status,
                    sl.response_time,
                    sl.timestamp as last_checked
                FROM devices d
                LEFT JOIN (
                    SELECT ip_address, status, response_time, timestamp,
                           ROW_NUMBER() OVER (PARTITION BY ip_address ORDER BY timestamp DESC) as rn
                    FROM status_logs
                ) sl ON d.ip_address = sl.ip_address AND sl.rn = 1
                ORDER BY d.name
            """)
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_recent_events(self, limit: int = 50) -> List[Dict]:
        """Get recent events."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.*, d.name as device_name
                FROM events e
                JOIN devices d ON e.ip_address = d.ip_address
                ORDER BY e.timestamp DESC
                LIMIT ?
            """, (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_uptime_stats(self, ip_address: str, hours: int = 24) -> Dict:
        """
        Calculate uptime statistics for a device.
        
        Args:
            ip_address: IP address of the device
            hours: Number of hours to analyze
            
        Returns:
            Dictionary with uptime statistics
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            since = datetime.now() - timedelta(hours=hours)
            
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_checks,
                    SUM(CASE WHEN status = 'online' THEN 1 ELSE 0 END) as online_count,
                    AVG(CASE WHEN status = 'online' THEN response_time END) as avg_response_time,
                    MIN(CASE WHEN status = 'online' THEN response_time END) as min_response_time,
                    MAX(CASE WHEN status = 'online' THEN response_time END) as max_response_time
                FROM status_logs
                WHERE ip_address = ? AND timestamp >= ?
            """, (ip_address, since))
            
            row = cursor.fetchone()
            
            if row['total_checks'] > 0:
                uptime_percentage = (row['online_count'] / row['total_checks']) * 100
            else:
                uptime_percentage = 0
            
            return {
                "total_checks": row['total_checks'],
                "online_count": row['online_count'],
                "uptime_percentage": round(uptime_percentage, 2),
                "avg_response_time": round(row['avg_response_time'], 2) if row['avg_response_time'] else None,
                "min_response_time": row['min_response_time'],
                "max_response_time": row['max_response_time']
            }
    
    def cleanup_old_logs(self, days: int = 30):
        """Remove logs older than specified days."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cutoff = datetime.now() - timedelta(days=days)
            
            cursor.execute("""
                DELETE FROM status_logs WHERE timestamp < ?
            """, (cutoff,))
            
            cursor.execute("""
                DELETE FROM events WHERE timestamp < ?
            """, (cutoff,))
            
            deleted_logs = cursor.rowcount
            print(f"Cleaned up {deleted_logs} old log entries")


# For testing purposes
if __name__ == "__main__":
    logger = Logger("test_network_monitor.db")
    
    # Add test device
    logger.add_device("192.168.1.1", "Test Router", "router")
    
    # Log some status
    logger.log_status("192.168.1.1", "online", 15.5)
    logger.log_event("192.168.1.1", "status_change", "offline", "online")
    
    # Get history
    history = logger.get_device_history("192.168.1.1")
    print(f"History entries: {len(history)}")
    
    # Get uptime stats
    stats = logger.get_uptime_stats("192.168.1.1")
    print(f"Uptime stats: {stats}")