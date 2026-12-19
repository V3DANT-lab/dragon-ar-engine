#!/usr/bin/env python3
"""Kamehameha — anime energy beam engine.

Usage:
    python main.py                 # webcam mode
    python main.py --demo          # synthetic demo (no camera)
    python main.py --demo --screenshot charge.png --screenshot-time ...
"""
import sys

from dotenv import load_dotenv

load_dotenv()

from kamehameha.app import run
from kamehameha.config import parse_args


def main() -> int:
    cfg = parse_args(sys.argv[1:])
    run(cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
