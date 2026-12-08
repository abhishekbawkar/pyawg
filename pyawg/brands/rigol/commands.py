# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar
"""Typed SCPI command definitions for Rigol DG1000Z instruments."""


def _command(
    name,
    parameters,
    command,
    return_type="None",
    operation="write",
    **options,
):
    return {
        "name": name,
        "parameters": parameters,
        "return_type": return_type,
        "operation": operation,
        "command": command,
        **options,
    }


def _setter(name, parameters, command, **options):
    return _command(name, parameters, command, **options)


def _getter(name, parameters, command, return_type, parser, **options):
    return _command(
        name, parameters, command, return_type, "query", parser=parser, **options
    )


CHANNEL = ("channel", "int", None)
NUMBER = {"type": "number"}
STRICT_NUMBER = {"type": "number", "strict": True}
BOOLEAN = {"type": "bool"}
COMMANDS = (
    _setter(
        "set_amplitude",
        (
            CHANNEL,
            ("amplitude", "Union[float, int]", None),
            ("unit", "AmplitudeUnit", "AmplitudeUnit.VPP"),
        ),
        "SOUR{channel}:VOLT {amplitude}{unit}",
        validation=(
            {"argument": "amplitude", **STRICT_NUMBER},
            {"argument": "unit", "type": "enum", "enum_type": "AmplitudeUnit"},
            {
                "argument": "amplitude",
                "type": "rigol_amplitude",
                "when": {"unit": "VPP"},
                "maximum_query": ":SOUR{channel}:VOLT? MAX",
                "minimum_query": ":SOUR{channel}:VOLT? MIN",
            },
        ),
        enum_arguments=("unit",),
    ),
    _setter(
        "set_burst_delay",
        (CHANNEL, ("delay", "Union[float, int]", None)),
        "SOUR{channel}:BURS:TDEL {delay}",
        validation=({"argument": "delay", **NUMBER, "minimum": 0},),
    ),
    _setter(
        "set_burst_cycles",
        (CHANNEL, ("cycles", "int", None)),
        "SOUR{channel}:BURS:NCYC {cycles}",
        validation=(
            {"argument": "cycles", "type": "int", "minimum": 1, "maximum": 1_000_000},
        ),
    ),
    _setter(
        "set_burst_idle_level",
        (CHANNEL, ("level", "Union[str, int]", None)),
        "SOUR{channel}:BURS:IDLE {level}",
        validation=(
            {
                "argument": "level",
                "type": "rigol_idle_level",
                "values": ("FPT", "TOP", "CENTER", "BOTTOM"),
                "minimum": 0,
                "maximum": 16383,
            },
        ),
        normalizers=("level",),
    ),
    _setter(
        "set_burst_mode",
        (CHANNEL, ("burst_mode", "BurstModeRigol", None)),
        "SOUR{channel}:BURS:MODE {burst_mode}",
        validation=(
            {"argument": "burst_mode", "type": "enum", "enum_type": "BurstModeRigol"},
        ),
        enum_arguments=("burst_mode",),
    ),
    _setter(
        "set_burst_period",
        (CHANNEL, ("period", "Union[float, int]", None)),
        "SOUR{channel}:BURS:INT:PER {period}",
        validation=({"argument": "period", **NUMBER, "minimum": 0},),
    ),
    _setter(
        "set_burst_state",
        (CHANNEL, ("state", "bool", None)),
        "SOUR{channel}:BURS {state}",
        validation=({"argument": "state", **BOOLEAN},),
        boolean_formats={"state": ("OFF", "ON")},
    ),
    _setter(
        "set_burst_trigger_source",
        (CHANNEL, ("trigger_source", "BurstTriggerSource", None)),
        "SOUR{channel}:BURS:TRIG:SOUR {trigger_source}",
        validation=(
            {
                "argument": "trigger_source",
                "type": "enum",
                "enum_type": "BurstTriggerSource",
            },
        ),
        enum_arguments=("trigger_source",),
    ),
    _setter(
        "set_duty_cycle",
        (CHANNEL, ("duty_cycle", "Union[float, int]", None)),
        "SOUR{channel}:FUNC:SQU:DCYC {duty_cycle}",
        validation=(
            {"argument": "duty_cycle", **NUMBER, "minimum": 0, "maximum": 100},
        ),
    ),
    _command(
        "set_frequency",
        (
            CHANNEL,
            ("frequency", "Union[float, int]", None),
            ("unit", "FrequencyUnit", "FrequencyUnit.HZ"),
        ),
        "SOUR{channel}:FREQ {frequency}{unit}",
        validator="frequency",
        enum_arguments=("unit",),
    ),
    _getter("get_frequency", (CHANNEL,), "SOUR{channel}:FREQ?", "float", "float"),
    _setter(
        "set_offset",
        (CHANNEL, ("offset_voltage", "Union[float, int]", None)),
        "SOUR{channel}:VOLT:OFFS {offset_voltage}",
        validation=({"argument": "offset_voltage", **NUMBER},),
    ),
    _setter(
        "set_output",
        (CHANNEL, ("state", "bool", None)),
        "OUTP{channel} {state}",
        validation=({"argument": "state", **BOOLEAN},),
        boolean_formats={"state": ("OFF", "ON")},
    ),
    _setter(
        "set_output_load",
        (CHANNEL, ("load", "Union[float, int, OutputLoad]", None)),
        "OUTP{channel}:LOAD {load}",
        validation=({"argument": "load", "type": "output_load"},),
        value_maps={"load": {"HZ": "INF", "INF": "INF"}},
    ),
    _setter(
        "set_phase",
        (CHANNEL, ("phase", "Union[float, int]", None)),
        "SOUR{channel}:PHAS {phase}",
        validation=(
            {"argument": "phase", **NUMBER, "minimum": 0, "maximum": 360},
        ),
    ),
    _setter(
        "set_pulse_width",
        (
            CHANNEL,
            ("pulse_width", "Union[float, int]", None),
            ("unit", "PulseWidthUnit", "PulseWidthUnit.S"),
        ),
        "SOUR{channel}:PULS:WIDT {pulse_width}",
        validation=(
            {"argument": "pulse_width", **NUMBER, "minimum": 0},
            {"argument": "unit", "type": "enum", "enum_type": "PulseWidthUnit"},
        ),
        unit_conversions={
            "pulse_width": {
                "unit": "unit",
                "values": {"S": 1, "MS": 0.001, "US": 0.000001},
            }
        },
    ),
    _setter(
        "set_waveform",
        (CHANNEL, ("waveform_type", "WaveformType", None)),
        "SOUR{channel}:FUNC {waveform_type}",
        validation=(
            {"argument": "waveform_type", "type": "enum", "enum_type": "WaveformType"},
        ),
        enum_arguments=("waveform_type",),
        value_maps={
            "waveform_type": {
                "SINE": "SIN",
                "SQUARE": "SQU",
                "PULSE": "PULS",
                "NOISE": "NOIS",
            }
        },
    ),
    _setter(
        "sync_phase",
        (("channel", "int", "1"),),
        "SOUR{channel}:PHAS:SYNC",
    ),
    _setter("trigger_burst", (CHANNEL,), "SOUR{channel}:BURS:TRIG"),
    _getter("get_amplitude", (CHANNEL,), "SOUR{channel}:VOLT?", "float", "float"),
    _getter("get_burst_delay", (CHANNEL,), "SOUR{channel}:BURS:TDEL?", "float", "float"),
    _getter("get_burst_cycles", (CHANNEL,), "SOUR{channel}:BURS:NCYC?", "Union[int, str]", "int_or_inf"),
    _getter("get_burst_idle_level", (CHANNEL,), "SOUR{channel}:BURS:IDLE?", "Union[str, int]", "int_or_str"),
    _getter(
        "get_burst_mode",
        (CHANNEL,),
        "SOUR{channel}:BURS:MODE?",
        "BurstModeRigol",
        "enum",
        parser_type="BurstModeRigol",
    ),
    _getter("get_burst_period", (CHANNEL,), "SOUR{channel}:BURS:INT:PER?", "float", "float"),
    _getter("get_burst_state", (CHANNEL,), "SOUR{channel}:BURS?", "bool", "bool"),
    _getter(
        "get_burst_trigger_source",
        (CHANNEL,),
        "SOUR{channel}:BURS:TRIG:SOUR?",
        "BurstTriggerSource",
        "enum",
        parser_type="BurstTriggerSource",
    ),
    _getter("get_duty_cycle", (CHANNEL,), "SOUR{channel}:FUNC:SQU:DCYC?", "float", "float"),
    _getter("get_offset", (CHANNEL,), "SOUR{channel}:VOLT:OFFS?", "float", "float"),
    _getter("get_output", (CHANNEL,), "OUTP{channel}?", "bool", "bool"),
    _getter(
        "get_output_load",
        (CHANNEL,),
        "OUTP{channel}:LOAD?",
        "Union[float, int, OutputLoad]",
        "rigol_output_load",
        parser_type="OutputLoad",
    ),
    _getter("get_phase", (CHANNEL,), "SOUR{channel}:PHAS?", "float", "float"),
    _getter("get_pulse_width", (CHANNEL,), "SOUR{channel}:PULS:WIDT?", "float", "float"),
    _getter(
        "get_waveform",
        (CHANNEL,),
        "SOUR{channel}:FUNC?",
        "WaveformType",
        "enum",
        parser_type="WaveformType",
        parser_values={
            "SIN": "SINE",
            "SQU": "SQUARE",
            "PULS": "PULSE",
            "NOIS": "NOISE",
        },
    ),
)

DOCUMENTATION = {
    "set_amplitude": "Set the output amplitude for a channel.",
    "set_burst_delay": "Set the delay before a channel's burst starts.",
    "set_burst_cycles": "Set the number of cycles emitted in each triggered burst.",
    "set_burst_idle_level": "Set the output level while the burst generator is idle.",
    "set_burst_mode": "Select triggered, gated, or infinite burst operation.",
    "set_burst_period": "Set the interval between internally triggered bursts.",
    "set_burst_state": "Enable or disable burst mode on a channel.",
    "set_burst_trigger_source": "Select the source that triggers a burst.",
    "set_duty_cycle": "Set the duty cycle of the square waveform.",
    "set_frequency": "Set the output frequency for a channel.",
    "get_frequency": "Read the output frequency for a channel in hertz.",
    "set_offset": "Set the waveform's DC offset voltage.",
    "set_output": "Enable or disable a channel's output.",
    "set_output_load": "Configure the output load for a channel.",
    "set_phase": "Set the waveform phase for a channel.",
    "set_pulse_width": "Set the pulse width using the specified time unit.",
    "set_waveform": "Select the waveform shape for a channel.",
    "sync_phase": "Synchronize the phase of the selected channel.",
    "trigger_burst": "Issue a manual trigger to start a burst.",
    "get_amplitude": "Read the channel's output amplitude in volts peak-to-peak.",
    "get_burst_delay": "Read the delay before a channel's burst starts, in seconds.",
    "get_burst_cycles": "Read the number of cycles emitted in each burst.",
    "get_burst_idle_level": "Read the output level used while burst generation is idle.",
    "get_burst_mode": "Read the channel's configured burst mode.",
    "get_burst_period": "Read the interval between internally triggered bursts, in seconds.",
    "get_burst_state": "Check whether burst mode is enabled on a channel.",
    "get_burst_trigger_source": "Read the source configured to trigger a burst.",
    "get_duty_cycle": "Read the square waveform's duty cycle as a percentage.",
    "get_offset": "Read the waveform's DC offset voltage.",
    "get_output": "Check whether a channel's output is enabled.",
    "get_output_load": "Read the output load configured for a channel.",
    "get_phase": "Read the waveform phase for a channel, in degrees.",
    "get_pulse_width": "Read the pulse width in seconds.",
    "get_waveform": "Read the waveform shape configured for a channel.",
}
