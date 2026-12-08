# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar

from __future__ import annotations

from collections.abc import Iterator

import pytest


class FakeInstrument:
    """Small VXI-11 stand-in for tests that must not require physical hardware."""

    def __init__(self, ip_addr: str, model: str) -> None:
        self.ip_addr = ip_addr
        self.model = model
        self.commands: list[str] = []
        self.responses: dict[str, str] = {}
        self.closed = False

    def clear(self) -> None:
        pass

    def ask(self, command: str) -> str:
        if command in self.responses:
            return self.responses[command]
        if command == "*IDN?":
            return f"{'Rigol Technologies' if self.model.startswith('DG') else 'Siglent Technologies'},{self.model},TEST123,1.0"
        if command == "SOUR1:FREQ?":
            return "10000"
        if command == "C1:BSWV?":
            return "C1:BSWV WVTP,SINE,FRQ,10000HZ,PERI,0.0001S,AMP,2V"
        responses = {
            ":SYST:CHAN:NUM?": "2",
            ":SOUR:FREQ? MAX": "60000000",
            ":SOUR:FREQ? MIN": "0.001",
            ":SOUR:VOLT:AMPL? MAX": "10",
            ":SOUR:VOLT:AMPL? MIN": "0.001",
            ":SOUR1:VOLT? MAX": "10",
            ":SOUR1:VOLT? MIN": "0.001",
        }
        return responses.get(command, "")

    def write(self, command: str) -> None:
        self.commands.append(command)

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def fake_instrument(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[FakeInstrument]]:
    import pyawg.base

    instruments: list[FakeInstrument] = []

    def create_instrument(ip_addr: str) -> FakeInstrument:
        instrument = FakeInstrument(ip_addr, "DG1032Z")
        instruments.append(instrument)
        return instrument

    monkeypatch.setattr(pyawg.base.vxi11, "Instrument", create_instrument)
    monkeypatch.setattr(pyawg.base.time, "sleep", lambda _: None)
    yield instruments
