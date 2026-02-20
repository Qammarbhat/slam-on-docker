#!/usr/bin/env python3
"""
MCU Mock - Microcontroller Simulator
Listens for actuation commands from Raspberry Pi and logs them.
"""

import socket
import json
import logging
from datetime import datetime
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - MCU - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/mcu_commands.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def start_mcu_listener(host='0.0.0.0', port=5002):
    """
    Start TCP listener for actuation commands from Raspberry Pi.
    
    Expected command format (JSON):
    {
        "timestamp": "2026-02-20T10:30:45.123456",
        "command_type": "thrust",
        "left_thrust": 0.75,
        "right_thrust": 0.75,
        "heading": 45.0
    }
    """
    logger.info(f"=== MCU Mock Listener Starting ===")
    logger.info(f"Listening on {host}:{port}")
    logger.info(f"Waiting for actuation commands from Raspberry Pi...")
    
    # Create TCP socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((host, port))
        server_socket.listen(5)
        logger.info(f"MCU Mock ready and listening on port {port}")
        
        while True:
            # Accept connection from Pi
            client_socket, client_address = server_socket.accept()
            logger.info(f"Connection established from {client_address}")
            
            try:
                # Receive data
                data = client_socket.recv(4096)
                
                if data:
                    # Try to parse as JSON
                    try:
                        command = json.loads(data.decode('utf-8'))
                        logger.info(f"Command received: {json.dumps(command, indent=2)}")
                        
                        # Log specific command details
                        if command.get('command_type') == 'thrust':
                            logger.info(
                                f"THRUST COMMAND - "
                                f"Left: {command.get('left_thrust', 0):.2f}, "
                                f"Right: {command.get('right_thrust', 0):.2f}, "
                                f"Heading: {command.get('heading', 0):.1f}°"
                            )
                        
                        # Send acknowledgement back to Pi
                        ack = json.dumps({
                            "status": "ACK",
                            "timestamp": datetime.now().isoformat(),
                            "received_command": command.get('command_type', 'unknown')
                        })
                        client_socket.sendall(ack.encode('utf-8'))
                        
                    except json.JSONDecodeError:
                        # Log raw data if not JSON
                        logger.warning(f"Non-JSON data received: {data.decode('utf-8', errors='ignore')}")
                        client_socket.sendall(b"NACK: Invalid JSON format")
                
            except Exception as e:
                logger.error(f"Error handling connection: {e}")
            
            finally:
                client_socket.close()
                
    except KeyboardInterrupt:
        logger.info("MCU Mock shutting down...")
    except Exception as e:
        logger.error(f"Server error: {e}")
    finally:
        server_socket.close()
        logger.info("MCU Mock stopped")

if __name__ == "__main__":
    start_mcu_listener()
