#!/usr/bin/env python3
"""
kingwen_game_tick.py — King Wen Link FSK Bridge & Wander Clock
===========================================================
Synchronizes King Wen's 8-second Wander clock with Jarvis.
Uses ggwave for FSK audio encoding (internal buffer mode).
Hamiltonian tension modulates amplitude, Jacobian modulates frequency drift.

Author: POG3 Sovereign Stack
"""

import sys
import time
import math
import asyncio
import logging
from typing import Dict, Any, Optional

try:
    import ggwave
    import numpy as np
    HAS_GGWAVE = True
except ImportError:
    HAS_GGWAVE = False

logger = logging.getLogger(__name__)

# FSK configuration (King Wen Link bands)
GGWAVE_PROTOCOL = 1  # Fast protocol

PHASE_TO_BAND = {
    'void':            0,
    'past':            1,
    'present':         2,
    'future':          3,
    'transition':      4,
    'resolution':      5,
    'dissolution':     6,
    'crystallization': 7,
}

BAND_TO_PHASE = {v: k for k, v in PHASE_TO_BAND.items()}

class King Wen LinkFSK:
    """Encodes/Decodes Hermes Voice Modes using ggwave FSK over internal byte buffers."""
    def __init__(self):
        if not HAS_GGWAVE:
            logger.warning("ggwave not found. Falling back to simple byte signaling.")
            self.instance = None
        else:
            self.instance = ggwave.init()

    def encode(self, phase_name: str, tension: float, jacobian_magnitude: float) -> bytes:
        """Encode phase into audio bytes. Tension -> amplitude, Jacobian -> freq shift logic."""
        if not HAS_GGWAVE:
            # Fallback
            return f"PHASE:{phase_name}:T={tension:.3f}:J={jacobian_magnitude:.3f}".encode('utf-8')
        
        # Prepare the data to encode. We encode the phase name and Hamiltonian metadata.
        payload = f"{phase_name}|{tension:.4f}|{jacobian_magnitude:.4f}".encode('utf-8')
        
        # In a real FSK over ggwave, we would adjust internal parameters.
        # Here we just generate the waveform payload using the ggwave protocol.
        # Volume maps directly from tension. Range 10 to 100.
        volume = max(10, min(100, int(tension * 100)))
        waveform = ggwave.encode(payload, protocolId=GGWAVE_PROTOCOL, volume=volume, instance=self.instance)
        
        # waveform is a byte array representing the audio samples.
        return waveform

    def decode(self, audio_bytes: bytes) -> Optional[Dict[str, Any]]:
        """Decode audio bytes back to phase information."""
        if not HAS_GGWAVE:
            try:
                s = audio_bytes.decode('utf-8')
                if s.startswith("PHASE:"):
                    parts = s.split(":")
                    return {
                        'phase': parts[1],
                        'tension': float(parts[2].split("=")[1]),
                        'jacobian_magnitude': float(parts[3].split("=")[1])
                    }
            except Exception:
                pass
            return None
        
        # Use ggwave to decode
        res = ggwave.decode(self.instance, audio_bytes)
        if res:
            try:
                data = res.decode('utf-8')
                parts = data.split('|')
                return {
                    'phase': parts[0],
                    'tension': float(parts[1]) if len(parts) > 1 else 0.5,
                    'jacobian_magnitude': float(parts[2]) if len(parts) > 2 else 0.0
                }
            except Exception as e:
                logger.error(f"Failed to parse ggwave payload: {e}")
        return None


class KingWenGameTick:
    """Manages the 8-second Wander Clock for King Wen."""
    def __init__(self, tick_interval: float = 8.0):
        self.tick_interval = tick_interval
        self.fsk = King Wen LinkFSK()
        self._running = False
        self._task = None
        self._listeners = []

    def register_listener(self, callback):
        self._listeners.append(callback)

    async def start(self):
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _loop(self):
        while self._running:
            # Simulate King Wen changing phase / wandering
            # In a real integration, it queries the hexagram substrate for the current phase
            await asyncio.sleep(self.tick_interval)

    def trigger_phase_change(self, phase_name: str, tension: float = 0.5, jacobian: float = 0.0):
        """Called when King Wen resolves a new state."""
        # Encode via King Wen Link
        audio_burst = self.fsk.encode(phase_name, tension, jacobian)
        
        # Distribute internal buffer to listeners (Jarvis)
        for listener in self._listeners:
            # Check if callback is a coroutine
            if asyncio.iscoroutinefunction(listener):
                asyncio.create_task(listener(audio_burst))
            else:
                listener(audio_burst)


class JarvisPreConsultReceiver:
    """Jarvis background receiver for King Wen Link M2M audio."""
    def __init__(self, game_tick: KingWenGameTick):
        self.game_tick = game_tick
        self.game_tick.register_listener(self.on_fsk_burst)
        self.last_phase = None

    async def on_fsk_burst(self, audio_bytes: bytes):
        """Decodes burst and fires pre-consult context injection."""
        data = self.game_tick.fsk.decode(audio_bytes)
        if data:
            phase = data.get('phase', 'unknown')
            tension = data.get('tension', 0.5)
            self.last_phase = phase
            
            # Urgent consult trigger if amplitude (tension) > 0.7
            if tension > 0.7:
                logger.warning(f"URGENT CONSULT TRIGGERED by King Wen. Phase: {phase}, Tension: {tension:.2f}")
            else:
                logger.info(f"Background phase sync received. King Wen phase: {phase}")

# ═════════════════════════════════════════════════════════════════════════════
# EXAMPLE USAGE / TEST
# ═════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    async def main():
        tick = KingWenGameTick(tick_interval=1.0)
        receiver = JarvisPreConsultReceiver(tick)
        
        print("Starting King Wen Link FSK test bridge...")
        
        # Test encode / decode without actually running the tick loop
        print("Triggering phase change: crystal (high tension)")
        tick.trigger_phase_change("crystal", tension=0.85, jacobian=1.2)
        
        await asyncio.sleep(0.5)
        
        print("Triggering phase change: whisper (low tension)")
        tick.trigger_phase_change("whisper", tension=0.3, jacobian=0.1)
        
        await asyncio.sleep(0.5)
        print("Test complete.")
        
    asyncio.run(main())
