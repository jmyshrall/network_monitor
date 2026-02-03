#!/usr/bin/env python3
"""
Network Monitor - Main Application Entry Point

A comprehensive network monitoring solution that tracks device availability,
measures latency, and provides a web-based dashboard for visualization.
"""
import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from api.server import NetworkMonitorServer


def main():
    """Main entry point for the application."""
    print("""
╔═══════════════════════════════════════════════════════════════════╗
║                    Network Monitor v1.0                           ║
║           Real-time Network Device Monitoring System              ║
╚═══════════════════════════════════════════════════════════════════╝
    """)
    
    # Initialize and start server
    server = NetworkMonitorServer(
        config_path='config/devices.json',
        host='0.0.0.0',
        port=5000
    )
    
    server.start(debug=False)


if __name__ == "__main__":
    main()