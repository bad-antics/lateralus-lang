"""
lateralus_lang/package_manager.py — Package manager and TOML manifest parser.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Union