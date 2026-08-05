import sys
import subprocess

subprocess.run([
    sys.executable,
    "-m",
    "PyInstaller",
    "--onefile",
    "--windowed",
    "--name",
    "Afterday Analytics",
    "main.py"
], check=True)