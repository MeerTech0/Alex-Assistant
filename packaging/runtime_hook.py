"""Early runtime settings for the frozen desktop app."""
import os
import sys

# Do not write bytecode into the installation directory.
sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
