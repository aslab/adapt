# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (P-5 everything logged; S10 replay; PF-05; IF-12)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""JSON-lines log of A3Sys: every record stamped with the level in force."""
import json
import os
import threading
import time
from typing import Iterator, Optional


class Recorder:
    def __init__(self, directory: Optional[str], prefix: str = 'a3sys', path: Optional[str] = None):
        self.path = path
        if self.path is None and directory:
            os.makedirs(directory, exist_ok=True)
            stamp = time.strftime('%Y%m%dT%H%M%S')
            self.path = os.path.join(directory, f'{prefix}_{stamp}_{os.getpid()}.jsonl')
        self._lock = threading.Lock()
        self._handle = open(self.path, 'a', encoding='utf-8') if self.path else None
        self.records = 0

    def write(self, record: dict) -> None:
        if self._handle is None:
            return
        line = json.dumps(record, default=str, sort_keys=True)
        with self._lock:
            self._handle.write(line + '\n')
            self._handle.flush()
            self.records += 1

    def close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None


def read_log(path: str) -> Iterator[dict]:
    with open(path, 'r', encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if line:
                yield json.loads(line)
