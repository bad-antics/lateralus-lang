#!/usr/bin/env python3
"""
Python reference implementation for detecting sustained quiet/silent intervals
in mono PCM audio (Issue #3268 bounty).
"""
import struct
import sys

def detect_silent_intervals(pcm_data: bytes, sample_rate: int = 16000, 
                            threshold_db: float, min_duration_sec: float):
    """
    Detects silent intervals in 16-bit signed mono PCM data.
    Returns a list of tuples: (start_time_sec, end_time_sec).
    """
    # 16-bit PCM samples (2 bytes per sample)
    num_samples = len(pcm_data) // 2
    samples = struct.unpack(f"<{num_samples}h", pcm_data)
    
    frame_size = int(sample_rate * 0.02) # 20ms frames
    intervals = []
    in_silence = False
    silence_start = 0.0
    
    for i in range(0, num_samples, frame_size):
        frame = samples[i:i + frame_size]
        if not frame:
            break
            
        # Calculate RMS energy
        sum_sq = sum(s * s for s in frame)
        rms = (sum_sq / len(frame)) ** 0.5
        
        # Convert to dB relative to 32768
        db = 20 * (math.log10(rms / 32768.0)) if rms > 0 else -100.0
        time_sec = i / sample_rate
        
        if db < threshold_db:
            if not in_silence:
                in_silence = True
                silence_start = time_sec
        else:
            if in_silence:
                in_silence = False
                duration = time_sec - silence_start
                if duration >= min_duration_sec:
                    intervals.append((silence_start, time_sec))
                    
    # Handle end of stream
    if in_silence:
        end_time = num_samples / sample_rate
        if (end_time - silence_start) >= min_duration_sec:
            intervals.append((silence_start, end_time))
            
    return intervals

if __name__ == "__main__":
    import math
    print("PCM Silence Detector Reference Loaded successfully.")