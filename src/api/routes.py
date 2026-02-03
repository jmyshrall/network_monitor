"""
API Routes Module
Defines all API endpoints for the network monitor.
"""
from flask import jsonify, request
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask
    from monitor import Scanner
    from api.database import Database


def register_routes(app: 'Flask', scanner: 'Scanner', db: 'Database'):
    """
    Register all API routes with the Flask app.
    
    Args:
        app: Flask application instance
        scanner: Scanner instance for device monitoring
        db: Database instance for data access
    """
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        return jsonify({
            "status": "ok",
            "message": "Network Monitor API is running"
        })
    
    @app.route('/api/devices', methods=['GET'])
    def get_devices():
        """Get all monitored devices with their current status."""
        try:
            devices = scanner.get_all_devices()
            return jsonify({
                "success": True,
                "devices": [device.to_dict() for device in devices]
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/devices/<ip_address>', methods=['GET'])
    def get_device(ip_address: str):
        """Get details for a specific device."""
        try:
            device = scanner.get_device(ip_address)
            if device:
                return jsonify({
                    "success": True,
                    "device": device.to_dict()
                })
            else:
                return jsonify({
                    "success": False,
                    "error": "Device not found"
                }), 404
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/devices/<ip_address>/history', methods=['GET'])
    def get_device_history(ip_address: str):
        """Get status history for a device."""
        try:
            hours = int(request.args.get('hours', 24))
            history = db.get_device_history(ip_address, hours)
            return jsonify({
                "success": True,
                "history": history
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/devices/<ip_address>/stats', methods=['GET'])
    def get_device_stats(ip_address: str):
        """Get uptime statistics for a device."""
        try:
            hours = int(request.args.get('hours', 24))
            stats = db.get_device_stats(ip_address, hours)
            return jsonify({
                "success": True,
                "stats": stats
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/devices', methods=['POST'])
    def add_device():
        """Add a new device to monitor."""
        try:
            data = request.get_json()
            
            if not data or 'ip_address' not in data or 'name' not in data:
                return jsonify({
                    "success": False,
                    "error": "Missing required fields: ip_address and name"
                }), 400
            
            from monitor import Device
            device = Device(
                ip_address=data['ip_address'],
                name=data['name'],
                device_type=data.get('device_type', 'unknown')
            )
            
            scanner.add_device(device)
            db.add_device(device.ip_address, device.name, device.device_type)
            
            return jsonify({
                "success": True,
                "device": device.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 400
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/devices/<ip_address>', methods=['DELETE'])
    def remove_device(ip_address: str):
        """Remove a device from monitoring."""
        try:
            device = scanner.get_device(ip_address)
            if not device:
                return jsonify({
                    "success": False,
                    "error": "Device not found"
                }), 404
            
            scanner.remove_device(ip_address)
            return jsonify({
                "success": True,
                "message": f"Device {ip_address} removed"
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/statistics', methods=['GET'])
    def get_statistics():
        """Get overall monitoring statistics."""
        try:
            stats = scanner.get_statistics()
            return jsonify({
                "success": True,
                "statistics": stats
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/events', methods=['GET'])
    def get_events():
        """Get recent status change events."""
        try:
            limit = int(request.args.get('limit', 50))
            events = db.get_recent_events(limit)
            return jsonify({
                "success": True,
                "events": events
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
    
    @app.route('/api/scan', methods=['POST'])
    def trigger_scan():
        """Manually trigger a scan of all devices."""
        try:
            results = scanner.scan_once()
            return jsonify({
                "success": True,
                "message": "Scan completed",
                "results": {
                    ip: {
                        "status": data["device"].status,
                        "response_time": data["device"].response_time,
                        "status_changed": data["status_changed"]
                    }
                    for ip, data in results.items()
                }
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500