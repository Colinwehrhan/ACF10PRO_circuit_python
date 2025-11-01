import time
import board
import digitalio
import wifi
import socketpool
import ipaddress
import os

# UDP configuration
UDP_HOST = "255.255.255.255"  # Broadcast address
UDP_PORT = 12345

# Set up the GPIO pin connected to the transistor's Collector (via R2)
sensor_pin = digitalio.DigitalInOut(board.D13)
sensor_pin.direction = digitalio.Direction.INPUT

# Use a pull-up resistor. The pin will be HIGH (True) when the sensor
# is OFF, and will be pulled LOW (False) by the transistor when
# the sensor is ON.
sensor_pin.pull = digitalio.Pull.UP

def connect_to_wifi():
    """Connect to WiFi network"""
    print(f"Trying to connect to {os.getenv('CIRCUITPY_WIFI_SSID')}...")
    wifi.radio.connect(ssid=os.getenv("CIRCUITPY_WIFI_SSID"), password=os.getenv("CIRCUITPY_WIFI_PASSWORD"))
    print(f"Connected to {os.getenv('CIRCUITPY_WIFI_SSID')}")
    print(f"IP address: {wifi.radio.ipv4_address}")

def setup_udp_socket():
    """Set up UDP socket for broadcasting"""
    pool = socketpool.SocketPool(wifi.radio)
    sock = pool.socket(socketpool.SocketPool.AF_INET, socketpool.SocketPool.SOCK_DGRAM)
    
    # Enable broadcast
    sock.setsockopt(socketpool.SocketPool.SOL_SOCKET, socketpool.SocketPool.SO_BROADCAST, 1)
    
    return sock

def broadcast_sensor_state(sock, state):
    """Broadcast sensor state over UDP"""
    try:
        message = f"SENSOR_STATE:{state}"
        sock.sendto(message.encode('utf-8'), (UDP_HOST, UDP_PORT))
        print(f"Broadcasted: {message}")
    except Exception as e:
        print(f"UDP broadcast error: {e}")

# Initialize WiFi and UDP
try:
    connect_to_wifi()
    udp_socket = setup_udp_socket()
    print(f"UDP broadcasting to {UDP_HOST}:{UDP_PORT}")
except Exception as e:
    print(f"Network setup error: {e}")
    udp_socket = None

print("Sensor test started. Bring an object near the sensor.")

# Track previous state to only broadcast on changes
previous_state = None

while True:
    current_state = sensor_pin.value
    
    # Print current status
    if current_state == False:  # LOW when sensor is active (detecting)
        status = "DETECTED"
    else:  # HIGH when sensor is inactive
        status = "NO_OBJECT"
    
    print(f"Sensor: {status}")
    
    # Broadcast state change over UDP
    if udp_socket and current_state != previous_state:
        broadcast_sensor_state(udp_socket, status)
        previous_state = current_state
    
    time.sleep(0.1)