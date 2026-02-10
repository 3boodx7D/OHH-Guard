"""
Alarm System — uses Windows built-in winsound for reliable audio.
No external files or pygame needed.
"""

import threading
import winsound


class AlarmSystem:
    """Alarm that plays alternating beeps through the system speaker."""

    def __init__(self, alarm_file=None):
        self.is_playing = False
        self._thread = None

    def _play_loop(self):
        """Alternating 880Hz / 660Hz beeps — impossible to sleep through."""
        while self.is_playing:
            try:
                winsound.Beep(880, 150)   # high tone, 150ms
                if not self.is_playing:
                    break
                winsound.Beep(660, 150)   # low tone, 150ms
            except Exception:
                break

    def start(self):
        """Start the alarm (runs in a background thread)."""
        if not self.is_playing:
            self.is_playing = True
            self._thread = threading.Thread(target=self._play_loop, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop the alarm."""
        self.is_playing = False

    def release(self):
        """Clean up."""
        self.stop()
