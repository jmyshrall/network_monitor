"""
Pinger Module
Handles pinging devices to check their availability and measure latency.
"""
import subprocess
import platform
import re
from typing import Tuple, Optional


class Pinger:
    """Handles network ping operations."""
    
    def __init__(self, timeout: int = 2, count: int = 1):
        """
        Initialize the pinger.
        
        Args:
            timeout: Timeout in seconds for each ping
            count: Number of ping packets to send
        """
        self.timeout = timeout
        self.count = count
        self.system = platform.system().lower()
    
    def ping(self, ip_address: str) -> Tuple[bool, Optional[float]]:
        """
        Ping a device and return its status and response time.
        
        Args:
            ip_address: IP address to ping
            
        Returns:
            Tuple of (is_online: bool, response_time: float or None)
        """
        try:
            # Build ping command based on OS
            if self.system == "windows":
                command = [
                    "ping",
                    "-n", str(self.count),
                    "-w", str(self.timeout * 1000),  # Windows uses milliseconds
                    ip_address
                ]
            else:  # Linux, macOS, etc.
                command = [
                    "ping",
                    "-c", str(self.count),
                    "-W", str(self.timeout),
                    ip_address
                ]
            
            # Execute ping
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=self.timeout + 1
            )
            
            # Check if ping was successful
            is_online = result.returncode == 0
            
            # Extract response time if online
            response_time = None
            if is_online:
                response_time = self._parse_response_time(result.stdout)
            
            return is_online, response_time
            
        except subprocess.TimeoutExpired:
            return False, None
        except Exception as e:
            print(f"Error pinging {ip_address}: {e}")
            return False, None
    
    def _parse_response_time(self, ping_output: str) -> Optional[float]:
        """
        Parse the response time from ping output.
        
        Args:
            ping_output: Raw output from ping command
            
        Returns:
            Response time in milliseconds or None
        """
        try:
            # Pattern matches: time=X.XXms or time=Xms
            if self.system == "windows":
                # Windows format: time=XXms or time<1ms
                match = re.search(r'time[=<](\d+(?:\.\d+)?)ms', ping_output, re.IGNORECASE)
            else:
                # Unix format: time=X.XXX ms
                match = re.search(r'time=(\d+(?:\.\d+)?)\s*ms', ping_output, re.IGNORECASE)
            
            if match:
                return float(match.group(1))
            return None
            
        except Exception:
            return None


# For testing purposes
if __name__ == "__main__":
    pinger = Pinger(timeout=2)
    
    # Test with localhost
    print("Testing pinger with localhost (127.0.0.1)...")
    is_online, response_time = pinger.ping("127.0.0.1")
    print(f"Status: {'Online' if is_online else 'Offline'}")
    if response_time:
        print(f"Response time: {response_time:.2f}ms")