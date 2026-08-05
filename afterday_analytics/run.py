#!/usr/bin/env python
"""
Simple runner for Afterday Analytics Studio.
"""

import sys
import os

# Add the current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Now import and run
from core.app import DashboardApp

if __name__ == "__main__":
    app = DashboardApp()
    app.mainloop()