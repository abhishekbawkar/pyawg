# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar

from __future__ import annotations

import inspect

import pytest

import pyawg.base
from pyawg import (
    AmplitudeUnit,
    FrequencyUnit,
    PulseWidthUnit,
    RigolDG1000Z,
    SiglentSDG1000X,
    WaveformType,
    awg_control,
)
from pyawg.exceptions import UnsupportedModel

from conftest import FakeInstrument
from pyawg._generated.rigol_commands import RigolCommands
from pyawg._generated.siglent_commands import SiglentCommands


def test_generated_methods_have_parameter_and_behavior_docstrings() -> None:
    for command_class in (RigolCommands, SiglentCommands):
        for method_name, method in command_class.__dict__.items():
            if not callable(method) or method_name.startswith("_"):
                continue
            method_docs = inspect.getdoc(method)

            assert method_docs is not None, method_name
            assert "Args:" in method_docs, method_name
            assert "Returns:" in method_docs, method_name
            assert "SCPI:" in method_docs, method_name

    rigol_docs = inspect.getdoc(RigolDG1000Z.set_frequency)
    siglent_burst_docs = inspect.getdoc(SiglentSDG1000X.set_burst_run_state)
    siglent_cycles_docs = inspect.getdoc(SiglentSDG1000X.set_burst_cycles)

    assert rigol_docs is not None
    assert "FrequencyUnit" in rigol_docs
    assert "HZ, KHZ, or MHZ" in rigol_docs
    assert "Returns:" in rigol_docs
    assert "SCPI:" in rigol_docs

    assert siglent_burst_docs is not None
    assert "Available only on SDG1000X Plus models." in siglent_burst_docs
    assert "True" in siglent_burst_docs
    assert "False" in siglent_burst_docs

    assert siglent_cycles_docs is not None
    assert "'INF'" in siglent_cycles_docs
    assert "Enable burst with set_burst_state" in siglent_cycles_docs


def test_rigol_commands_run_through_fake_instrument(fake_instrument) -> None:
    awg = RigolDG1000Z("192.0.2.10")

    awg.set_waveform(1, WaveformType.SQUARE)
    awg.set_amplitude(1, 2.5, AmplitudeUnit.VPP)
    awg.set_output(1, True)

    assert fake_instrument[-1].commands == [
        "SOUR1:FUNC SQU",
        "SOUR1:VOLT 2.5VPP",
        "OUTP1 ON",
    ]


@pytest.mark.parametrize(
    ("method", "args", "expected_command"),
    [
        ("set_burst_delay", (1, 0.25), "SOUR1:BURS:TDEL 0.25"),
        ("set_burst_cycles", (1, 5), "SOUR1:BURS:NCYC 5"),
        ("set_burst_idle_level", (1, "top"), "SOUR1:BURS:IDLE TOP"),
        ("set_burst_period", (1, 2.5), "SOUR1:BURS:INT:PER 2.5"),
        ("set_burst_state", (1, True), "SOUR1:BURS ON"),
        ("set_duty_cycle", (1, 25), "SOUR1:FUNC:SQU:DCYC 25"),
        ("set_offset", (1, -0.5), "SOUR1:VOLT:OFFS -0.5"),
        ("set_phase", (1, 90), "SOUR1:PHAS 90"),
        (
            "set_pulse_width",
            (1, 10, PulseWidthUnit.mS),
            "SOUR1:PULS:WIDT 0.01",
        ),
        ("sync_phase", (), "SOUR1:PHAS:SYNC"),
        ("trigger_burst", (1,), "SOUR1:BURS:TRIG"),
    ],
)
def test_rigol_setters_write_expected_commands(
    fake_instrument, method: str, args: tuple, expected_command: str
) -> None:
    awg = RigolDG1000Z("192.0.2.25")

    getattr(awg, method)(*args)

    assert fake_instrument[-1].commands == [expected_command]


@pytest.mark.parametrize(
    ("method", "response", "expected"),
    [
        ("get_burst_delay", "0.25", 0.25),
        ("get_burst_cycles", "5", 5),
        ("get_burst_cycles", "INF", "INF"),
        ("get_burst_state", "ON", True),
        ("get_output", "OFF", False),
    ],
)
def test_rigol_getters_parse_fake_instrument_responses(
    fake_instrument, method: str, response: str, expected
) -> None:
    awg = RigolDG1000Z("192.0.2.26")
    command = {
        "get_burst_delay": "SOUR1:BURS:TDEL?",
        "get_burst_cycles": "SOUR1:BURS:NCYC?",
        "get_burst_state": "SOUR1:BURS?",
        "get_output": "OUTP1?",
    }[method]
    fake_instrument[-1].responses[command] = response

    assert getattr(awg, method)(1) == expected


@pytest.mark.parametrize(
    ("run", "expected_command"),
    [
        (True, "C1:BURSt:RSTAT RUN"),
        (False, "C1:BURSt:RSTAT STOP"),
    ],
)
def test_siglent_plus_burst_run_state_writes_expected_command(
    run: bool, expected_command: str
) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    instrument = FakeInstrument("192.0.2.27", "SDG1032X Plus")
    awg.device = instrument
    awg.model = instrument.model
    awg.MAX_CHANNELS = 2

    awg.set_burst_run_state(1, run)

    assert instrument.commands == [expected_command]


def test_siglent_standard_model_rejects_plus_burst_run_state() -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    instrument = FakeInstrument("192.0.2.28", "SDG1032X")
    awg.device = instrument
    awg.model = instrument.model
    awg.MAX_CHANNELS = 2

    with pytest.raises(UnsupportedModel):
        awg.set_burst_run_state(1, True)

    assert instrument.commands == []


def test_siglent_frequency_uses_requested_unit(fake_instrument) -> None:
    instrument = FakeInstrument("192.0.2.11", "SDG1032X")
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.device = instrument
    awg.model = "SDG1032X"
    awg.MAX_CHANNELS = 2
    awg.MAX_FREQUENCY = 30_000_000
    awg.MIN_FREQUENCY = 0

    awg.set_frequency(1, 10, FrequencyUnit.KHZ)

    assert instrument.commands == ["C1:BSWV FRQ,10000"]


def test_generated_rigol_frequency_getter_returns_float(fake_instrument) -> None:
    awg = RigolDG1000Z("192.0.2.20")

    assert awg.get_frequency(1) == 10_000.0
    assert isinstance(awg.get_frequency(1), float)


def test_generated_siglent_frequency_getter_parses_hz_suffix(fake_instrument) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.device = FakeInstrument("192.0.2.21", "SDG1032X")
    awg.MAX_CHANNELS = 2
    awg.MAX_FREQUENCY = 30_000_000
    awg.MIN_FREQUENCY = 0

    assert awg.get_frequency(1) == 10_000.0


def test_generated_siglent_getters_parse_boolean_and_unitless_fields(monkeypatch) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.MAX_CHANNELS = 2
    responses = {
        "C1:BTWV?": "C1:BTWV STATE,ON",
        "C1:BSWV?": "C1:BSWV DUTY,50,PHSE,90",
    }
    monkeypatch.setattr(awg, "query", lambda command: responses[command])

    assert awg.get_burst_state(1) is True
    assert awg.get_duty_cycle(1) == 50.0
    assert awg.get_phase(1) == 90.0


def test_siglent_parameter_getters_share_the_typed_query_path(monkeypatch) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.MAX_CHANNELS = 2
    queries: list[str] = []

    def query(command: str) -> str:
        queries.append(command)
        if command == "C1:BTWV?":
            return "C1:BTWV TIME,5,STATE,ON"
        return "C1:BSWV WVTP,SINE,FRQ,10000HZ"

    monkeypatch.setattr(awg, "query", query)

    assert awg.get_burst_parameter(1, "cycles") == "5"
    assert awg.get_channel_wave_parameter(1, "waveform_type") == "SINE"
    assert queries == ["C1:BTWV?", "C1:BSWV?"]


def test_factory_selects_rigol_from_identification(fake_instrument) -> None:
    awg = awg_control("192.0.2.12")

    assert isinstance(awg, RigolDG1000Z)
    assert len(fake_instrument) == 2
    assert fake_instrument[0].closed


def test_factory_selects_siglent_from_identification(monkeypatch) -> None:
    instrument_instances: list[FakeInstrument] = []

    def create_instrument(ip_addr: str) -> FakeInstrument:
        instrument = FakeInstrument(ip_addr, "SDG1032X")
        instrument_instances.append(instrument)
        return instrument

    monkeypatch.setattr(pyawg.base.vxi11, "Instrument", create_instrument)
    monkeypatch.setattr(pyawg.base.time, "sleep", lambda _: None)

    awg = awg_control("192.0.2.13")

    assert isinstance(awg, SiglentSDG1000X)
    assert len(instrument_instances) == 2
    assert instrument_instances[0].closed


def test_factory_closes_identification_connection_when_id_reply_is_invalid(
    monkeypatch,
) -> None:
    instrument = FakeInstrument("192.0.2.14", "DG1032Z")

    def invalid_id_reply(command: str) -> str:
        return "invalid" if command == "*IDN?" else ""

    monkeypatch.setattr(instrument, "ask", invalid_id_reply)
    monkeypatch.setattr(
        pyawg.base.vxi11, "Instrument", lambda _: instrument
    )

    with pytest.raises(ValueError):
        awg_control("192.0.2.14")

    assert instrument.closed


def test_rigol_frequency_limit_is_checked_after_unit_conversion(
    fake_instrument,
) -> None:
    awg = RigolDG1000Z("192.0.2.15")

    with pytest.raises(ValueError):
        awg.set_frequency(1, 61, FrequencyUnit.MHZ)

    assert fake_instrument[-1].commands == []


def test_rigol_amplitude_uses_current_channel_limits(fake_instrument) -> None:
    awg = RigolDG1000Z("192.0.2.22")

    with pytest.raises(ValueError, match="current load and frequency"):
        awg.set_amplitude(1, 11)

    assert fake_instrument[-1].commands == []


def test_siglent_frequency_limit_is_checked_after_unit_conversion(
    fake_instrument,
) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.device = FakeInstrument("192.0.2.16", "SDG1032X")
    awg.MAX_CHANNELS = 2
    awg.MAX_FREQUENCY = 30_000_000
    awg.MIN_FREQUENCY = 0

    with pytest.raises(ValueError):
        awg.set_frequency(1, 31, FrequencyUnit.MHZ)

    assert awg.device.commands == []


def test_siglent_burst_setters_use_common_query_and_write_path(monkeypatch) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    instrument = FakeInstrument("192.0.2.23", "SDG1032X")
    awg.device = instrument
    awg.MAX_CHANNELS = 2
    queries: list[str] = []

    def query(command: str) -> str:
        queries.append(command)
        return "C1:BTWV STATE,ON"

    monkeypatch.setattr(awg, "query", query)
    awg.set_burst_delay(1, 0.25)

    assert queries == ["C1:BTWV?"]
    assert instrument.commands == ["C1:BTWV DLAY,0.25"]


def test_siglent_pulse_width_conversion_and_period_check(monkeypatch) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    instrument = FakeInstrument("192.0.2.24", "SDG1032X")
    awg.device = instrument
    awg.MAX_CHANNELS = 2
    monkeypatch.setattr(
        awg,
        "query",
        lambda command: "C1:BSWV PERI,1S",
    )

    awg.set_pulse_width(1, 10, PulseWidthUnit.mS)

    assert instrument.commands == ["C1:BSWV WIDTH,0.01"]


def test_siglent_rejects_amplitude_units_not_supported_by_basic_wave_command(
    fake_instrument,
) -> None:
    awg = SiglentSDG1000X.__new__(SiglentSDG1000X)
    awg.device = FakeInstrument("192.0.2.17", "SDG1032X")
    awg.MAX_CHANNELS = 2
    awg.MIN_AMPLITUDE = 0.001
    awg.MAX_AMPLITUDE = 20

    with pytest.raises(ValueError, match="VPP"):
        awg.set_amplitude(1, 2, AmplitudeUnit.VRMS)

    assert awg.device.commands == []


def test_output_load_enum_values_map_to_each_instruments_high_impedance_syntax() -> None:
    from pyawg import OutputLoad

    rigol = RigolDG1000Z.__new__(RigolDG1000Z)
    rigol.device = FakeInstrument("192.0.2.18", "DG1032Z")
    rigol.MAX_CHANNELS = 2
    rigol.set_output_load(1, OutputLoad.HZ)
    assert rigol.device.commands == ["OUTP1:LOAD INF"]

    siglent = SiglentSDG1000X.__new__(SiglentSDG1000X)
    siglent.device = FakeInstrument("192.0.2.19", "SDG1032X")
    siglent.MAX_CHANNELS = 2
    siglent.set_output_load(1, OutputLoad.INF)
    assert siglent.device.commands == ["C1:OUTP LOAD,HZ"]
