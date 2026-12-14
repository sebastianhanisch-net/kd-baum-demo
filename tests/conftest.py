"""Gemeinsame Einrichtung: der Wurzelordner steht im Suchpfad; die Hilfsdatei tests/reference_trees.py ist als Modul `reference_trees` importierbar."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
