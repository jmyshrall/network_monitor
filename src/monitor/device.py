"""
Device Model
Represents a network device with its properties and status.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Device:
    """Represents a network device to monitor."""
    
    ip_address: str
    name: str
    device_type: str = "unknown"
    status: str = "unknown"  # online, offline, unknown
    last_seen: Optional[datetime] = None
    response_time: Optional[float] = None  # in milliseconds
    
    def __post_init__(self):
        """Validate IP address format."""
        parts = self.ip_address.split('.')
        if len(parts) != 4:
            raise ValueError(f"Invalid IP address: {self.ip_address}")
        try:
            for part in parts:
                num = int(part)
                if not 0 <= num <= 255:
                    raise ValueError(f"Invalid IP address: {self.ip_address}")
        except ValueError:
            raise ValueError(f"Invalid IP address: {self.ip_address}")
    
    def update_status(self, is_online: bool, response_time: Optional[float] = None):
        """Update the device status based on ping result."""
        self.status = "online" if is_online else "offline"
        self.response_time = response_time
        if is_online:
            self.last_seen = datetime.now()
    
    def to_dict(self):
        """Convert device to dictionary for JSON serialization."""
        return {
            "ip_address": self.ip_address,
            "name": self.name,
            "device_type": self.device_type,
            "status": self.status,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "response_time": self.response_time
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        """Create device from dictionary."""
        device = cls(
            ip_address=data["ip_address"],
            name=data["name"],
            device_type=data.get("device_type", "unknown")
        )
        if data.get("status"):
            device.status = data["status"]
        if data.get("last_seen"):
            device.last_seen = datetime.fromisoformat(data["last_seen"])
        if data.get("response_time"):
            device.response_time = data["response_time"]
        return device