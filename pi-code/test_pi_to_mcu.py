#!/usr/bin/env python3
"""
Test script to send actuation commands from Pi to MCU Mock
Usage: python3 test_pi_to_mcu.py
"""

import socket
import json
from datetime import datetime
import time

def send_command_to_mcu(command_data, mcu_host='mcu-mock', mcu_port=5002):
    """
    Send actuation command to MCU mock.
    """
    try:
        # Create socket
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(5)
        
        # Connect to MCU
        print(f"Connecting to MCU at {mcu_host}:{mcu_port}...")
        client_socket.connect((mcu_host, mcu_port))
        print("Connected!")
        
        # Send command
        command_json = json.dumps(command_data)
        print(f"Sending command: {command_json}")
        client_socket.sendall(command_json.encode('utf-8'))
        
        # Wait for acknowledgement
        ack = client_socket.recv(1024)
        print(f"MCU Response: {ack.decode('utf-8')}")
        
        client_socket.close()
        return True
        
    except Exception as e:
        print(f"Error sending command: {e}")
        return False

if __name__ == "__main__":
    print("=== Pi to MCU Communication Test ===\n")
    
    # Test Command 1: Forward thrust
    command1 = {
        "timestamp": datetime.now().isoformat(),
        "command_type": "thrust",
        "left_thrust": 0.75,
        "right_thrust": 0.75,
        "heading": 0.0
    }
    
    print("Test 1: Sending forward thrust command...")
    send_command_to_mcu(command1)
    time.sleep(1)
    
    # Test Command 2: Turn right
    command2 = {
        "timestamp": datetime.now().isoformat(),
        "command_type": "thrust",
        "left_thrust": 0.8,
        "right_thrust": 0.4,
        "heading": 45.0
    }
    
    print("\nTest 2: Sending turn right command...")
    send_command_to_mcu(command2)
    time.sleep(1)
    
    # Test Command 3: Stop
    command3 = {
        "timestamp": datetime.now().isoformat(),
        "command_type": "thrust",
        "left_thrust": 0.0,
        "right_thrust": 0.0,
        "heading": 0.0
    }
    
    print("\nTest 3: Sending stop command...")
    send_command_to_mcu(command3)
    
    print("\n=== Test Complete ===")