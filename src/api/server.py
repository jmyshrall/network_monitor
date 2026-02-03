"""
Server Module
Flask web server for the Network Monitor API and dashboard.
"""
from flask import Flask, send_from_directory
from flask_cors import CORS
import os
import json
from typing import List
from monitor import Device, Scanner
from api.database import Database
from api.routes import register_routes


class NetworkMonitorServer:
    """Flask server for the Network Monitor application."""
    
    def __init__(self, config_path: str = "config/devices.json", 
                 host: str = "0.0.0.0", port: int = 5000):
        """
        Initialize the server.
        
        Args:
            config_path: Path to devices configuration file
            host: Host address to bind to
            port: Port to listen on
        """
        self.host = host
        self.port = port
        self.config_path = config_path
        
        # Initialize Flask app
        self.app = Flask(__name__, 
                         static_folder='../dashboard',
                         static_url_path='')
        CORS(self.app)  # Enable CORS for all routes
        
        # Initialize database
        self.db = Database()
        
        # Load devices and initialize scanner
        devices = self._load_devices()
        self.scanner = Scanner(devices, interval=30, timeout=2)
        
        # Register status change callback
        self.scanner.register_callback(self._on_status_change)
        
        # Register API routes
        register_routes(self.app, self.scanner, self.db)
        
        # Register dashboard route
        @self.app.route('/')
        def serve_dashboard():
            return send_from_directory(self.app.static_folder, 'index.html')
        
        @self.app.route('/<path:path>')
        def serve_static(path):
            return send_from_directory(self.app.static_folder, path)
    
    def _load_devices(self) -> List[Device]:
        """Load devices from configuration file."""
        if not os.path.exists(self.config_path):
            print(f"Config file not found: {self.config_path}")
            print("Creating default configuration...")
            self._create_default_config()
        
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            devices = []
            for device_config in config.get('devices', []):
                device = Device.from_dict(device_config)
                devices.append(device)
                
                # Add to database
                self.db.add_device(
                    device.ip_address, 
                    device.name, 
                    device.device_type
                )
            
            print(f"Loaded {len(devices)} devices from configuration")
            return devices
            
        except Exception as e:
            print(f"Error loading devices: {e}")
            return []
    
    def _create_default_config(self):
        """Create a default configuration file."""
        default_config = {
            "devices": [
                {
                    "ip_address": "8.8.8.8",
                    "name": "Google DNS",
                    "device_type": "server"
                },
                {
                    "ip_address": "1.1.1.1",
                    "name": "Cloudflare DNS",
                    "device_type": "server"
                },
                {
                    "ip_address": "192.168.1.1",
                    "name": "Default Gateway",
                    "device_type": "router"
                }
            ]
        }
        
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(default_config, f, indent=2)
        
        print(f"Created default configuration at {self.config_path}")
    
    def _on_status_change(self, device: Device, status_changed: bool):
        """Callback for device status changes."""
        if status_changed:
            # Get previous status from database
            device_info = self.db.get_device_details(device.ip_address)
            old_status = device_info['status'] if device_info else 'unknown'
            
            # Log the event
            self.db.log_event(
                device.ip_address,
                'status_change',
                old_status,
                device.status
            )
            
            print(f"[EVENT] {device.name} ({device.ip_address}): {old_status} -> {device.status}")
        
        # Always log the status check
        self.db.log_status(device.ip_address, device.status, device.response_time)
    
    def start(self, debug: bool = False):
        """Start the server."""
        print(f"\n{'='*60}")
        print(f"  Network Monitor Server")
        print(f"{'='*60}")
        print(f"  Dashboard: http://{self.host}:{self.port}")
        print(f"  API: http://{self.host}:{self.port}/api")
        print(f"  Monitoring {len(self.scanner.get_all_devices())} devices")
        print(f"{'='*60}\n")
        
        # Start scanner
        self.scanner.start()
        
        try:
            # Start Flask server
            self.app.run(host=self.host, port=self.port, debug=debug, use_reloader=False)
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            self.scanner.stop()
            print("Server stopped")


def main():
    """Main entry point for the server."""
    server = NetworkMonitorServer()
    server.start()


if __name__ == "__main__":
    main()