"""
Subtitle reading speed checker for identifying captions that are too fast to read.
Part of the Lateralus Python tooling suite (Issue #3561).
"""

import re
import math
from typing import List, Dict, Any, Union

class SubtitleCue:
    def __init__(self, number: int, start_time: float, end_time: float, text: str):
        self.number = number
        self.start_time = start_time
        self.end_time = end_time
        self.text = text

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time

    @property
    def clean_text(self) -> str:
        # Remove HTML/subtitle tags like <i>, <b>, {y:i}, etc.
        cleaned = re.sub(r'<[^>]+>', '', self.text)
        cleaned = re.sub(r'\{[^}]+\}', '', cleaned)
        # Normalize whitespace across multiline captions
        return ' '.join(cleaned.split())

    @property
    def character_count(self) -> int:
        return len(self.clean_text)

    @property
    def characters_per_second(self) -> float:
        dur = self.duration
        if dur <= 0:
            return float('inf') if self.character_count > 0 else 0.0
        return self.character_count / dur


class SubtitleSpeedChecker:
    def __init__(self, max_cps: float = 21.0):
        """
        Initialize the checker with a maximum acceptable characters per second (cps).
        Standard professional reading speed is often around 15-20 cps.
        """
        self.max_cps = max_cps

    def analyze_cues(self, cues: List[SubtitleCue]) -> List[Dict[str, Any]]:
        """
        Analyze a list of subtitle cues and return those exceeding max_cps
        or having zero/negative duration with text.
        """
        violations = []
        for cue in cues:
            cps = cue.characters_per_second
            dur = cue.duration
            
            is_zero_duration = dur <= 0 and cue.character_count > 0
            is_too_fast = cps > self.max_cps

            if is_too_fast or is_zero_duration:
                violations.append({
                    "cue_number": cue.number,
                    "start_time": cue.start_time,
                    "end_time": cue.end_time,
                    "duration": dur,
                    "character_count": cue.character_count,
                    "characters_per_second": cps if not math.isinf(cps) else 999999.0,
                    "text": cue.clean_text,
                    "zero_duration": is_zero_duration,
                    "too_fast": is_too_fast
                })
        return violations

    @staticmethod
    def parse_srt_time(time_str: str) -> float:
        """Convert SRT timestamp string (HH:MM:SS,ms) to seconds."""
        time_str = time_str.strip().replace(',', '.')
        parts = time_str.split(':')
        if len(parts) == 3:
            hours = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:
            minutes = float(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        return float(time_str)

    def analyze_srt_content(self, srt_content: str) -> List[Dict[str, Any]]:
        """Parse raw SRT content and return speed violations."""
        blocks = re.split(r'\n\s*\n', srt_content.strip())
        cues = []

        for block in blocks:
            lines = block.strip().splitlines()
            if len(lines) >= 3:
                try:
                    number = int(lines[0].strip())
                    time_line = lines[1]
                    if '-->' in time_line:
                        start_str, end_str = time_line.split('-->')
                        start_time = self.parse_srt_time(start_str)
                        end_time = self.parse_srt_time(end_str)
                        text = '\n'.join(lines[2:])
                        cues.append(SubtitleCue(number, start_time, end_time, text))
                except (ValueError, IndexError):
                    continue

        return self.analyze_cues(cues)