#!/usr/bin/env python3
"""
Test Script for Network Monitor Components

This script tests the core components independently.
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from monitor import Device, Pinger, Scanner, Logger
import time


def test_device():
    """Test Device model."""
    print("\n=== Testing Device Model ===")
    
    try:
        device = Device("192.168.1.1", "Test Router", "router")
        print(f"✓ Created device: {device.name} ({device.ip_address})")
        
        device.update_status(True, 15.5)
        print(f"✓ Updated status: {device.status}, Latency: {device.response_time}ms")
        
        device_dict = device.to_dict()
        print(f"✓ Serialized to dict: {len(device_dict)} fields")
        
        device2 = Device.from_dict(device_dict)
        print(f"✓ Deserialized from dict: {device2.name}")
        
    except Exception as e:
        print(f"✗ Error: {e}")


def test_pinger():
    """Test Pinger functionality."""
    print("\n=== Testing Pinger ===")
    
    pinger = Pinger(timeout=2)
    
    # Test with localhost (should always work)
    print("Testing with 127.0.0.1 (localhost)...")
    is_online, response_time = pinger.ping("127.0.0.1")
    
    if is_online:
        print(f"✓ Localhost is online")
        if response_time:
            print(f"✓ Response time: {response_time:.2f}ms")
    else:
        print("✗ Localhost ping failed")
    
    # Test with Google DNS
    print("\nTesting with 8.8.8.8 (Google DNS)...")
    is_online, response_time = pinger.ping("8.8.8.8")
    
    if is_online:
        print(f"✓ Google DNS is online")
        if response_time:
            print(f"✓ Response time: {response_time:.2f}ms")
    else:
        print("✗ Google DNS ping failed (may be blocked)")


def test_logger():
    """Test Logger database operations."""
    print("\n=== Testing Logger ===")
    
    # Use a test database
    test_db = "test_network_monitor.db"
    
    try:
        logger = Logger(test_db)
        print("✓ Logger initialized")
        
        # Add device
        logger.add_device("192.168.1.1", "Test Device", "router")
        print("✓ Device added to database")
        
        # Log status
        logger.log_status("192.168.1.1", "online", 12.5)
        print("✓ Status logged")
        
        # Log event
        logger.log_event("192.168.1.1", "status_change", "offline", "online")
        print("✓ Event logged")
        
        # Get history
        history = logger.get_device_history("192.168.1.1", hours=1)
        print(f"✓ Retrieved {len(history)} history entries")
        
        # Get stats
        stats = logger.get_uptime_stats("192.168.1.1", hours=1)
        print(f"✓ Uptime stats: {stats['uptime_percentage']}%")
        
        # Cleanup
        if os.path.exists(test_db):
            os.remove(test_db)
            print("✓ Test database cleaned up")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        if os.path.exists(test_db):
            os.remove(test_db)


def test_scanner():
    """Test Scanner with multiple devices."""
    print("\n=== Testing Scanner ===")
    
    devices = [
        Device("127.0.0.1", "Localhost", "computer"),
        Device("8.8.8.8", "Google DNS", "server"),
    ]
    
    scanner = Scanner(devices, interval=5, timeout=2)
    print(f"✓ Scanner created with {len(devices)} devices")
    
    # Register callback
    def on_change(device, changed):
        status_change = "changed" if changed else "checked"
        print(f"  [{device.name}] Status {status_change}: {device.status}")
    
    scanner.register_callback(on_change)
    print("✓ Callback registered")
    
    # Perform one scan
    print("\nPerforming scan...")
    results = scanner.scan_once()
    print(f"✓ Scan completed: {len(results)} devices checked")
    
    # Show results
    for device in scanner.get_all_devices():
        latency = f"{device.response_time:.1f}ms" if device.response_time else "N/A"
        print(f"  {device.name}: {device.status} ({latency})")
    
    # Get statistics
    stats = scanner.get_statistics()
    print(f"\n✓ Statistics:")
    print(f"  Total: {stats['total_devices']}")
    print(f"  Online: {stats['online']}")
    print(f"  Offline: {stats['offline']}")
    if stats['average_response_time']:
        print(f"  Avg latency: {stats['average_response_time']:.1f}ms")


def main():
    """Run all tests."""
    print("="*60)
    print("Network Monitor Component Tests")
    print("="*60)
    
    test_device()
    test_pinger()
    test_logger()
    test_scanner()
    
    print("\n" + "="*60)
    print("Tests completed!")
    print("="*60)


if __name__ == "__main__":
    main()