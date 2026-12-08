# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar

from __future__ import annotations

import logging

from .base import AWG
from ._generated.rigol_commands import RigolCommands


class RigolDG1000Z(RigolCommands, AWG):
    """Control a Rigol DG1000Z arbitrary waveform generator."""

    def __init__(self: RigolDG1000Z, ip_address: str) -> None:
        super().__init__(ip_address)
        logging.debug("RigolDG1000Z instance created.")

        self.MAX_CHANNELS = int(self.query(":SYST:CHAN:NUM?"))
        self.MAX_FREQUENCY = float(self.query(":SOUR:FREQ? MAX"))
        self.MIN_FREQUENCY = float(self.query(":SOUR:FREQ? MIN"))
        self.MAX_AMPLITUDE = float(self.query(":SOUR:VOLT:AMPL? MAX"))
        self.MIN_AMPLITUDE = float(self.query(":SOUR:VOLT:AMPL? MIN"))
