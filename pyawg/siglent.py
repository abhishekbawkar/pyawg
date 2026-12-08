# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar

from __future__ import annotations

import logging

from .base import AWG
from ._generated.siglent_commands import SiglentCommands


class SiglentSDG1000X(SiglentCommands, AWG):
    """Control a Siglent SDG1000X or SDG1000X Plus arbitrary waveform generator."""

    def __init__(self, ip_address: str) -> None:
        super().__init__(ip_address)
        logging.debug("SiglentSDG1000X instance created.")

        self.MAX_CHANNELS = 2
        self.MAX_FREQUENCY = 3e7 if "1032" in self.model else 6e7
        self.MIN_FREQUENCY = 0
        self.MAX_AMPLITUDE = 20.0
        self.MIN_AMPLITUDE = 0.001
        self.MAX_BURST_CYCLES = 1_000_000

    @staticmethod
    def _parse_reply(reply: str) -> dict:
        """Parse a Siglent `key,value,...` response, stopping at bare section markers."""
        return AWG._parse_siglent_reply(reply)
