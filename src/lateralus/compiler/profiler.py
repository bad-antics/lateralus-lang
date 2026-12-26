import time
from typing import Dict, List, Optional, Any

class CompilationPhaseRecord:
    def __init__(self, name: str, duration: float, success: bool):
        self.name = name
        self.duration = duration
        self.success = success

class CompilationProfiler:
    """Profiles compiler phases, ensuring all phases (successful and failed)
    are accurately tracked in count and total execution time metrics.
    """
    def __init__(self) -> None:
        self.phases: List[CompilationPhaseRecord] = []
        self._start_times: Dict[str, float] = {}

    def start_phase(self, name: str) -> None:
        """Mark the beginning of a compilation phase."""
        self._start_times[name] = time.perf_counter()

    def end_phase(self, name: str, success: bool = True) -> None:
        """Mark the end of a compilation phase, recording its duration and success status."""
        if name not in self._start_times:
            raise ValueError(f"Phase '{name}' was never started.")
        
        duration = time.perf_counter() - self._start_times.pop(name)
        self.phases.append(CompilationPhaseRecord(name=name, duration=duration, success=success))

    @property
    def total_time(self) -> float:
        """Return the total execution time across all recorded phases."""
        return sum(phase.duration for phase in self.phases)

    @property
    def phase_count(self) -> int:
        """Return the total number of recorded phases."""
        return len(self.phases)

    def get_summary(self) -> Dict[str, Any]:
        """Return a summary of compilation profiling statistics."""
        successful_count = sum(1 for p in self.phases if p.success)
        failed_count = sum(1 for p in self.phases if not p.success)
        return {
            "total_phases": self.phase_count,
            "successful_phases": successful_count,
            "failed_phases": failed_count,
            "total_time_seconds": self.total_time,
            "phases": [
                {
                    "name": p.name,
                    "duration_seconds": p.duration,
                    "success": p.success
                }
                for p in self.phases
            ]
        }