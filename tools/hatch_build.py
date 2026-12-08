# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar
"""Hatchling hook that generates brand-specific typed command methods."""

from __future__ import annotations

from pathlib import Path
import runpy

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    PLUGIN_NAME = "custom"

    def initialize(self, version: str, build_data: dict[str, object]) -> None:
        generator = Path(self.root) / "tools" / "generate_commands.py"
        runpy.run_path(str(generator))["generate"]()
