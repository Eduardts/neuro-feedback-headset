"""
BLE Client for Muse 2 EEG Headset
Connects via Bluetooth Low Energy and streams EEG data
"""
import asyncio
from bleak import BleakClient, BleakScanner
import struct
import time
from typing import Callable, Optional
import numpy as np


# Muse 2 UUIDs
MUSE_SERVICE_UUID = "0000fe89-0000-1000-8000-00805f9b34fb"
EEG_CHARACTERISTIC_UUIDS = [
    "00000273-0000-1000-8000-00805f9b34fb",  # TP9
    "00000274-0000-1000-8000-00805f9b34fb",  # AF7
    "00000275-0000-1000-8000-00805f9b34fb",  # AF8
    "00000276-0000-1000-8000-00805f9b34fb",  # TP10
]

GYRO_UUID = "00000273-0000-1000-8000-00805f9b34fb"
ACCELEROMETER_UUID = "00000274-0000-1000-8000-00805f9b34fb"


class MuseClient:
    """BLE client for Muse 2 headset"""
    
    def __init__(self, callback: Optional[Callable] = None):
        self.client: Optional[BleakClient] = None
        self.device_address: Optional[str] = None
        self.callback = callback
        self.is_streaming = False
        self.sample_rate = 256  # Hz
        self.channels = ['TP9', 'AF7', 'AF8', 'TP10']
        
        # Data buffers
        self.eeg_buffer = {ch: [] for ch in self.channels}
        self.timestamps = []
        
    async def scan_for_muse(self, timeout: float = 10.0) -> Optional[str]:
        """
        Scan for Muse devices
        
        Returns:
            Device address if found, None otherwise
        """
        print("Scanning for Muse devices...")
        devices = await BleakScanner.discover(timeout=timeout)
        
        for device in devices:
            if device.name and "Muse" in device.name:
                print(f"Found Muse device: {device.name} ({device.address})")
                return device.address
        
        print("No Muse devices found")
        return None
    
    async def connect(self, address: Optional[str] = None):
        """Connect to Muse device"""
        if address is None:
            address = await self.scan_for_muse()
            if address is None:
                raise Exception("No Muse device found")
        
        self.device_address = address
        print(f"Connecting to {address}...")
        
        self.client = BleakClient(address)
        await self.client.connect()
        print("Connected!")
        
        # Verify services
        services = await self.client.get_services()
        print(f"Available services: {len(services)}")
        
    async def disconnect(self):
        """Disconnect from Muse device"""
        if self.client and self.client.is_connected:
            await self.client.disconnect()
            print("Disconnected")
    
    def _parse_eeg_packet(self, sender, data: bytearray):
        """Parse EEG data packet"""
        # Muse sends 12 samples per packet (3 samples × 4 bytes each)
        # Each sample is a 12-bit value
        
        if len(data) < 20:
            return
        
        # Get channel index from sender
        channel_idx = EEG_CHARACTERISTIC_UUIDS.index(str(sender))
        channel = self.channels[channel_idx]
        
        # Parse samples (simplified - actual Muse protocol is more complex)
        samples = []
        for i in range(0, len(data), 2):
            if i + 1 < len(data):
                # Convert 12-bit to signed integer
                value = struct.unpack('>H', data[i:i+2])[0]
                # Convert to microvolts (Muse range is typically ±1600 µV)
                voltage = (value - 2048) * (1600.0 / 2048.0)
                samples.append(voltage)
        
        # Add to buffer
        self.eeg_buffer[channel].extend(samples)
        
        # Callback with data
        if self.callback:
            self.callback(channel, samples, time.time())
    
    async def start_streaming(self):
        """Start EEG data streaming"""
        if not self.client or not self.client.is_connected:
            raise Exception("Not connected to Muse device")
        
        print("Starting EEG stream...")
        
        # Subscribe to EEG characteristics
        for uuid in EEG_CHARACTERISTIC_UUIDS:
            try:
                await self.client.start_notify(uuid, self._parse_eeg_packet)
                print(f"Subscribed to {uuid}")
            except Exception as e:
                print(f"Could not subscribe to {uuid}: {e}")
        
        self.is_streaming = True
        print("Streaming started!")
    
    async def stop_streaming(self):
        """Stop EEG data streaming"""
        if not self.client or not self.client.is_connected:
            return
        
        print("Stopping EEG stream...")
        
        # Unsubscribe from characteristics
        for uuid in EEG_CHARACTERISTIC_UUIDS:
            try:
                await self.client.stop_notify(uuid)
            except Exception as e:
                print(f"Error stopping notify for {uuid}: {e}")
        
        self.is_streaming = False
        print("Streaming stopped")
    
    def get_buffered_data(self, channel: str, samples: int = 256) -> np.ndarray:
        """
        Get buffered EEG data for a channel
        
        Args:
            channel: Channel name (TP9, AF7, AF8, TP10)
            samples: Number of samples to return
        
        Returns:
            NumPy array of EEG data (µV)
        """
        if channel not in self.eeg_buffer:
            return np.array([])
        
        data = self.eeg_buffer[channel]
        if len(data) < samples:
            return np.array(data)
        
        return np.array(data[-samples:])
    
    def clear_buffer(self):
        """Clear all data buffers"""
        for channel in self.channels:
            self.eeg_buffer[channel] = []
        self.timestamps = []


class MockMuseClient(MuseClient):
    """Mock Muse client for testing without hardware"""
    
    def __init__(self, callback: Optional[Callable] = None):
        super().__init__(callback)
        self.mock_task = None
    
    async def connect(self, address: Optional[str] = None):
        """Mock connection"""
        print("Mock: Connected to simulated Muse device")
        self.device_address = "Mock:Muse:00:00:00"
        self.client = True  # Mock client
    
    async def disconnect(self):
        """Mock disconnection"""
        if self.mock_task:
            self.mock_task.cancel()
        print("Mock: Disconnected")
    
    async def start_streaming(self):
        """Start mock EEG streaming"""
        print("Mock: Starting EEG stream...")
        self.is_streaming = True
        self.mock_task = asyncio.create_task(self._generate_mock_data())
    
    async def stop_streaming(self):
        """Stop mock streaming"""
        self.is_streaming = False
        if self.mock_task:
            self.mock_task.cancel()
        print("Mock: Streaming stopped")
    
    async def _generate_mock_data(self):
        """Generate realistic mock EEG data"""
        t = 0
        while self.is_streaming:
            # Generate mock data for each channel
            for channel in self.channels:
                # Simulate EEG: alpha (8-13 Hz), beta (13-30 Hz), noise
                dt = 1.0 / self.sample_rate
                samples = []
                
                for _ in range(12):  # 12 samples per packet
                    # Alpha band (10 Hz dominant)
                    alpha = 50 * np.sin(2 * np.pi * 10 * t)
                    # Beta band (20 Hz)
                    beta = 20 * np.sin(2 * np.pi * 20 * t)
                    # Noise
                    noise = np.random.normal(0, 10)
                    
                    sample = alpha + beta + noise
                    samples.append(sample)
                    t += dt
                
                # Add to buffer
                self.eeg_buffer[channel].extend(samples)
                
                # Callback
                if self.callback:
                    self.callback(channel, samples, time.time())
            
            # Simulate packet rate (~50 Hz)
            await asyncio.sleep(0.02)


async def demo():
    """Demo of Muse BLE client"""
    
    def data_callback(channel, samples, timestamp):
        print(f"{channel}: {len(samples)} samples, mean={np.mean(samples):.2f} µV")
    
    # Use mock client for demo
    client = MockMuseClient(callback=data_callback)
    
    try:
        await client.connect()
        await client.start_streaming()
        
        # Stream for 10 seconds
        await asyncio.sleep(10)
        
        # Get buffered data
        data = client.get_buffered_data('AF7', samples=256)
        print(f"\nBuffered data shape: {data.shape}")
        print(f"Mean: {np.mean(data):.2f} µV")
        print(f"Std: {np.std(data):.2f} µV")
        
    finally:
        await client.stop_streaming()
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(demo())
