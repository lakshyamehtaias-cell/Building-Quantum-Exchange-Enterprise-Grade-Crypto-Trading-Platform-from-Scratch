"""Core module containing the main application and constants."""

import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from core.app import DashboardApp
from core.constants import *
from core.state import AppState
from core.utils import *

__all__ = ["DashboardApp", "AppState"]
