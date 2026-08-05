# main.py
"""
Entry point for Afterday Analytics Studio.
"""

from core.app import DashboardApp

if __name__ == "__main__":
    # Create and run the application
    app = DashboardApp()
    app.mainloop()