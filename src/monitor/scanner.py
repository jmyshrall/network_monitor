"""
Scanner Module
Manages the monitoring of multiple devices concurrently.
"""
import threading
import time
from typing import List, Dict, Callable, Optional
from datetime import datetime
from .device import Device
from .pinger import Pinger


class Scanner:
    """Manages concurrent monitoring of multiple network devices."""
    
    def __init__(self, devices: List[Device], interval: int = 30, timeout: int = 2):
        """
        Initialize the scanner.
        
        Args:
            devices: List of Device objects to monitor
            interval: Seconds between scan cycles
            timeout: Ping timeout in seconds
        """
        self.devices = {device.ip_address: device for device in devices}
        self.interval = interval
        self.pinger = Pinger(timeout=timeout)
        self.running = False
        self.scan_thread: Optional[threading.Thread] = None
        self.callbacks: List[Callable] = []
        self.lock = threading.Lock()
        self.last_scan: Optional[datetime] = None
    
    def add_device(self, device: Device):
        """Add a device to monitor."""
        with self.lock:
            self.devices[device.ip_address] = device
    
    def remove_device(self, ip_address: str):
        """Remove a device from monitoring."""
        with self.lock:
            if ip_address in self.devices:
                del self.devices[ip_address]
    
    def get_device(self, ip_address: str) -> Optional[Device]:
        """Get a device by IP address."""
        with self.lock:
            return self.devices.get(ip_address)
    
    def get_all_devices(self) -> List[Device]:
        """Get all monitored devices."""
        with self.lock:
            return list(self.devices.values())
    
    def register_callback(self, callback: Callable[[Device, bool], None]):
        """
        Register a callback to be called when device status changes.
        
        Args:
            callback: Function that takes (device, status_changed) as arguments
        """
        self.callbacks.append(callback)
    
    def scan_once(self) -> Dict[str, Dict]:
        """
        Perform a single scan of all devices.
        
        Returns:
            Dictionary mapping IP addresses to status information
        """
        results = {}
        threads = []
        
        def check_device(device: Device):
            """Check a single device and update its status."""
            old_status = device.status
            is_online, response_time = self.pinger.ping(device.ip_address)
            
            with self.lock:
                device.update_status(is_online, response_time)
                results[device.ip_address] = {
                    "device": device,
                    "status_changed": old_status != device.status
                }
            
            # Notify callbacks if status changed
            if old_status != device.status:
                for callback in self.callbacks:
                    try:
                        callback(device, True)
                    except Exception as e:
                        print(f"Error in callback: {e}")
        
        # Create threads for concurrent pinging
        with self.lock:
            device_list = list(self.devices.values())
        
        for device in device_list:
            thread = threading.Thread(target=check_device, args=(device,))
            thread.start()
            threads.append(thread)
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        self.last_scan = datetime.now()
        return results
    
    def start(self):
        """Start continuous monitoring."""
        if self.running:
            print("Scanner is already running")
            return
        
        self.running = True
        self.scan_thread = threading.Thread(target=self._scan_loop, daemon=True)
        self.scan_thread.start()
        print(f"Scanner started. Monitoring {len(self.devices)} devices every {self.interval} seconds.")
    
    def stop(self):
        """Stop continuous monitoring."""
        if not self.running:
            print("Scanner is not running")
            return
        
        self.running = False
        if self.scan_thread:
            self.scan_thread.join(timeout=5)
        print("Scanner stopped")
    
    def _scan_loop(self):
        """Internal loop for continuous scanning."""
        while self.running:
            try:
                self.scan_once()
            except Exception as e:
                print(f"Error during scan: {e}")
            
            # Sleep in small increments to allow for quick shutdown
            for _ in range(self.interval):
                if not self.running:
                    break
                time.sleep(1)
    
    def get_statistics(self) -> Dict:
        """Get overall statistics about monitored devices."""
        with self.lock:
            online = sum(1 for d in self.devices.values() if d.status == "online")
            offline = sum(1 for d in self.devices.values() if d.status == "offline")
            unknown = sum(1 for d in self.devices.values() if d.status == "unknown")
            
            avg_response_time = None
            response_times = [d.response_time for d in self.devices.values() 
                            if d.response_time is not None]
            if response_times:
                avg_response_time = sum(response_times) / len(response_times)
            
            return {
                "total_devices": len(self.devices),
                "online": online,
                "offline": offline,
                "unknown": unknown,
                "average_response_time": avg_response_time,
                "last_scan": self.last_scan.isoformat() if self.last_scan else None
            }


# For testing purposes
if __name__ == "__main__":
    # Create test devices
    test_devices = [
        Device("127.0.0.1", "Localhost", "computer"),
        Device("8.8.8.8", "Google DNS", "server"),
    ]
    
    # Create scanner
    scanner = Scanner(test_devices, interval=10)
    
    # Register callback
    def on_status_change(device: Device, changed: bool):
        if changed:
            print(f"[{datetime.now()}] {device.name} ({device.ip_address}) is now {device.status}")
    
    scanner.register_callback(on_status_change)
    
    # Perform one scan
    print("Performing single scan...")
    scanner.scan_once()
    
    # Print results
    for device in scanner.get_all_devices():
        print(f"{device.name}: {device.status} ({device.response_time}ms)")
    
    print("\nStatistics:", scanner.get_statistics())