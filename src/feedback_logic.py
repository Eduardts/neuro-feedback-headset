"""
Haptic Feedback Control Logic
Provides real-time neurofeedback based on alpha band power
"""
import asyncio
import time
from typing import Optional
from dsp_filters import RealTimeProcessor


class HapticFeedbackController:
    """Controls haptic feedback based on EEG alpha power"""
    
    def __init__(self, target_alpha_power: float = 100.0, tolerance: float = 20.0):
        """
        Initialize feedback controller
        
        Args:
            target_alpha_power: Target alpha power (µV²)
            tolerance: Tolerance range (µV²)
        """
        self.target = target_alpha_power
        self.tolerance = tolerance
        self.is_active = False
        
        # Feedback thresholds
        self.low_threshold = target_alpha_power - tolerance
        self.high_threshold = target_alpha_power + tolerance
        
    def compute_feedback(self, alpha_power: float) -> dict:
        """
        Compute feedback based on alpha power
        
        Args:
            alpha_power: Current alpha power
        
        Returns:
            Feedback dict with intensity and pattern
        """
        if alpha_power < self.low_threshold:
            # Too low - need to relax more
            intensity = min(1.0, (self.low_threshold - alpha_power) / self.target)
            return {
                'status': 'low',
                'intensity': intensity,
                'pattern': 'pulse',
                'message': 'Relax more - alpha power too low'
            }
        elif alpha_power > self.high_threshold:
            # Too high - possibly drowsy
            intensity = min(1.0, (alpha_power - self.high_threshold) / self.target)
            return {
                'status': 'high',
                'intensity': intensity * 0.5,
                'pattern': 'continuous',
                'message': 'Stay alert - alpha power too high'
            }
        else:
            # In target range
            return {
                'status': 'optimal',
                'intensity': 0.2,
                'pattern': 'gentle',
                'message': 'Optimal alpha state'
            }
    
    async def feedback_loop(self, processor: RealTimeProcessor, duration: int = 300):
        """
        Run feedback loop
        
        Args:
            processor: Real-time EEG processor
            duration: Duration in seconds
        """
        self.is_active = True
        start_time = time.time()
        
        print(f"Starting neurofeedback session (duration: {duration}s)")
        print(f"Target alpha power: {self.target:.1f} ± {self.tolerance:.1f} µV²\n")
        
        while self.is_active and (time.time() - start_time) < duration:
            alpha_power = processor.get_alpha_power()
            
            if alpha_power is not None:
                feedback = self.compute_feedback(alpha_power)
                
                # Log feedback
                print(f"[{time.time() - start_time:.1f}s] "
                      f"Alpha: {alpha_power:.2f} µV² | "
                      f"Status: {feedback['status']} | "
                      f"Intensity: {feedback['intensity']:.2f}")
                
                # In real implementation, send to haptic device here
                # self.send_haptic_signal(feedback)
            
            await asyncio.sleep(1.0)  # Update every second
        
        print("\nNeurofeedback session complete")
        self.is_active = False
    
    def stop(self):
        """Stop feedback loop"""
        self.is_active = False


if __name__ == "__main__":
    from dsp_filters import RealTimeProcessor
    import numpy as np
    
    print("Haptic Feedback Demo\n")
    
    # Create processor
    processor = RealTimeProcessor(sample_rate=256, window_size=256)
    
    # Simulate EEG data
    sample_rate = 256
    t = 0
    dt = 1.0 / sample_rate
    
    # Generate mock data stream
    async def mock_eeg_stream():
        nonlocal t
        while True:
            # Generate 12 samples
            samples = []
            for _ in range(12):
                alpha = 50 * np.sin(2 * np.pi * 10 * t)
                noise = np.random.normal(0, 10)
                samples.append(alpha + noise)
                t += dt
            
            processor.add_samples(samples)
            await asyncio.sleep(0.05)  # Simulate packet rate
    
    # Run demo
    async def demo():
        controller = HapticFeedbackController(target_alpha_power=100.0, tolerance=20.0)
        
        # Start mock EEG stream
        stream_task = asyncio.create_task(mock_eeg_stream())
        
        # Wait for buffer to fill
        await asyncio.sleep(2)
        
        # Run feedback for 10 seconds
        try:
            await controller.feedback_loop(processor, duration=10)
        finally:
            stream_task.cancel()
    
    asyncio.run(demo())
