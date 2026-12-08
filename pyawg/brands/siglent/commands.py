# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar
"""Typed SCPI command definitions for Siglent SDG1000X instruments."""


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
BURST_FIELDS = {
    "state": "STATE",
    "period": "PRD",
    "trigger_source": "TRSR",
    "trigger_mode": "TRMD",
    "cycles": "TIME",
    "delay": "DLAY",
    "mode": "GATE_NCYC",
    "counter": "COUNTER",
}
WAVE_FIELDS = {
    "waveform_type": "WVTP",
    "frequency": "FRQ",
    "period": "PERI",
    "amplitude": "AMP",
    "offset": "OFST",
    "high_level": "HLEV",
    "low_level": "LLEV",
    "phase": "PHSE",
    "duty_cycle": "DUTY",
    "pulse_width": "WIDTH",
    "rise": "RISE",
    "fall": "FALL",
    "delay": "DLY",
}

COMMANDS = (
    _getter(
        "get_burst_parameter",
        (CHANNEL, ("parameter", "str", None)),
        "C{channel}:BTWV?",
        "Optional[str]",
        "siglent_field_by_parameter",
        parser_parameter_map=BURST_FIELDS,
    ),
    _getter(
        "get_channel_wave_parameter",
        (CHANNEL, ("parameter", "str", None)),
        "C{channel}:BSWV?",
        "Optional[str]",
        "siglent_field_by_parameter",
        parser_parameter_map=WAVE_FIELDS,
        skip_channel_validation=True,
    ),
    _setter(
        "set_amplitude",
        (
            CHANNEL,
            ("amplitude", "Union[float, int]", None),
            ("unit", "AmplitudeUnit", "AmplitudeUnit.VPP"),
        ),
        "C{channel}:BSWV AMP,{amplitude}",
        validation=(
            {"argument": "amplitude", **STRICT_NUMBER},
            {"argument": "amplitude", "type": "siglent_amplitude"},
            {"argument": "unit", "type": "enum_value", "enum_type": "AmplitudeUnit", "value": "VPP"},
        ),
    ),
    _setter(
        "set_burst_cycles",
        (CHANNEL, ("cycles", "Union[int, str]", None)),
        "C{channel}:BTWV TIME,{cycles}",
        validation=(
            {
                "argument": "cycles",
                "type": "int_or_inf",
                "minimum": 1,
                "maximum_attribute": "MAX_BURST_CYCLES",
            },
        ),
        preconditions=("siglent_burst_on",),
    ),
    _setter(
        "set_burst_delay",
        (CHANNEL, ("delay", "Union[float, int]", None)),
        "C{channel}:BTWV DLAY,{delay}",
        validation=({"argument": "delay", **NUMBER, "minimum": 0},),
        preconditions=("siglent_burst_on",),
    ),
    _setter(
        "set_burst_mode",
        (CHANNEL, ("burst_mode", "BurstModeSiglent", None)),
        "C{channel}:BTWV GATE_NCYC,{burst_mode}",
        validation=(
            {
                "argument": "burst_mode",
                "type": "enum",
                "enum_type": "BurstModeSiglent",
            },
        ),
        enum_arguments=("burst_mode",),
        preconditions=("siglent_burst_on",),
    ),
    _setter(
        "set_burst_period",
        (CHANNEL, ("period", "Union[float, int]", None)),
        "C{channel}:BTWV PRD,{period}",
        validation=({"argument": "period", **NUMBER, "minimum": 0, "exclusive_minimum": True},),
        preconditions=("siglent_burst_on",),
    ),
    _setter(
        "set_burst_run_state",
        (CHANNEL, ("run", "bool", None)),
        "C{channel}:BURSt:RSTAT {run}",
        validation=({"argument": "run", **BOOLEAN},),
        boolean_formats={"run": ("STOP", "RUN")},
        preconditions=("siglent_plus",),
    ),
    _setter(
        "set_burst_state",
        (CHANNEL, ("state", "bool", None)),
        "C{channel}:BTWV STATE,{state}",
        validation=({"argument": "state", **BOOLEAN},),
        boolean_formats={"state": ("OFF", "ON")},
    ),
    _setter(
        "set_burst_trigger_source",
        (CHANNEL, ("trigger_source", "BurstTriggerSource", None)),
        "C{channel}:BTWV TRSR,{trigger_source}",
        validation=(
            {
                "argument": "trigger_source",
                "type": "enum",
                "enum_type": "BurstTriggerSource",
            },
        ),
        enum_arguments=("trigger_source",),
        preconditions=("siglent_burst_on",),
    ),
    _setter(
        "set_duty_cycle",
        (CHANNEL, ("duty_cycle", "Union[float, int]", None)),
        "C{channel}:BSWV DUTY,{duty_cycle}",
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
        "C{channel}:BSWV FRQ,{frequency_hz}",
        validator="frequency",
        transform="frequency_hz",
    ),
    _getter(
        "get_frequency",
        (CHANNEL,),
        "C{channel}:BSWV?",
        "float",
        "siglent_field_float",
        parser_key="FRQ",
        parser_unit="HZ",
    ),
    _setter(
        "set_offset",
        (CHANNEL, ("offset_voltage", "Union[float, int]", None)),
        "C{channel}:BSWV OFST,{offset_voltage}",
        validation=({"argument": "offset_voltage", **NUMBER},),
    ),
    _setter(
        "set_output",
        (CHANNEL, ("state", "bool", None)),
        "C{channel}:OUTP {state}",
        validation=({"argument": "state", **BOOLEAN},),
        boolean_formats={"state": ("OFF", "ON")},
    ),
    _setter(
        "set_output_load",
        (CHANNEL, ("load", "Union[float, int, OutputLoad]", None)),
        "C{channel}:OUTP LOAD,{load}",
        validation=({"argument": "load", "type": "output_load"},),
        value_maps={"load": {"HZ": "HZ", "INF": "HZ"}},
    ),
    _setter(
        "set_phase",
        (CHANNEL, ("phase", "Union[float, int]", None)),
        "C{channel}:BSWV PHSE,{phase}",
        validation=(
            {"argument": "phase", **NUMBER, "minimum": -360, "maximum": 360},
        ),
    ),
    _setter(
        "set_pulse_width",
        (
            CHANNEL,
            ("pulse_width", "Union[float, int]", None),
            ("unit", "PulseWidthUnit", "PulseWidthUnit.S"),
        ),
        "C{channel}:BSWV WIDTH,{pulse_width}",
        validation=(
            {
                "argument": "pulse_width",
                **NUMBER,
                "minimum": 0,
                "exclusive_minimum": True,
            },
            {"argument": "unit", "type": "enum", "enum_type": "PulseWidthUnit"},
        ),
        unit_conversions={
            "pulse_width": {
                "unit": "unit",
                "values": {"S": 1, "MS": 0.001, "US": 0.000001},
            }
        },
        preconditions=("siglent_pulse_width",),
    ),
    _setter(
        "set_waveform",
        (CHANNEL, ("waveform_type", "WaveformType", None)),
        "C{channel}:BSWV WVTP,{waveform_type}",
        validation=(
            {"argument": "waveform_type", "type": "enum", "enum_type": "WaveformType"},
        ),
        enum_arguments=("waveform_type",),
    ),
    _setter(
        "sync_phase",
        (("channel", "int", "1"),),
        "EQPHASE",
        skip_channel_validation=True,
    ),
    _setter("trigger_burst", (CHANNEL,), "C{channel}:BTWV MTRIG"),
    _getter(
        "get_amplitude",
        (CHANNEL,),
        "C{channel}:BSWV?",
        "float",
        "siglent_field_float",
        parser_key="AMP",
        parser_unit="V",
    ),
    _getter("get_burst_cycles", (CHANNEL,), "C{channel}:BTWV?", "Union[int, str]", "siglent_field_int", parser_key="TIME"),
    _getter("get_burst_delay", (CHANNEL,), "C{channel}:BTWV?", "float", "siglent_field_float", parser_key="DLAY", parser_unit="S"),
    _getter(
        "get_burst_mode",
        (CHANNEL,),
        "C{channel}:BTWV?",
        "BurstModeSiglent",
        "siglent_field_enum",
        parser_key="GATE_NCYC",
        parser_type="BurstModeSiglent",
    ),
    _getter("get_burst_period", (CHANNEL,), "C{channel}:BTWV?", "float", "siglent_field_float", parser_key="PRD", parser_unit="S"),
    _getter("get_burst_state", (CHANNEL,), "C{channel}:BTWV?", "bool", "siglent_field_bool", parser_key="STATE"),
    _getter(
        "get_burst_trigger_source",
        (CHANNEL,),
        "C{channel}:BTWV?",
        "BurstTriggerSource",
        "siglent_field_enum",
        parser_key="TRSR",
        parser_type="BurstTriggerSource",
    ),
    _getter("get_duty_cycle", (CHANNEL,), "C{channel}:BSWV?", "float", "siglent_field_float", parser_key="DUTY"),
    _getter("get_offset", (CHANNEL,), "C{channel}:BSWV?", "float", "siglent_field_float", parser_key="OFST", parser_unit="V"),
    _getter("get_output", (CHANNEL,), "C{channel}:OUTP?", "bool", "siglent_output_bool"),
    _getter(
        "get_output_load",
        (CHANNEL,),
        "C{channel}:OUTP?",
        "Union[float, int, OutputLoad]",
        "siglent_output_load",
        parser_type="OutputLoad",
    ),
    _getter("get_phase", (CHANNEL,), "C{channel}:BSWV?", "float", "siglent_field_float", parser_key="PHSE"),
    _getter("get_pulse_width", (CHANNEL,), "C{channel}:BSWV?", "float", "siglent_field_float", parser_key="WIDTH", parser_unit="S"),
    _getter(
        "get_waveform",
        (CHANNEL,),
        "C{channel}:BSWV?",
        "WaveformType",
        "siglent_field_enum",
        parser_key="WVTP",
        parser_type="WaveformType",
    ),
)

DOCUMENTATION = {
    "get_burst_parameter": "Read one burst setting from the channel's burst configuration.",
    "get_channel_wave_parameter": "Read one waveform setting from the channel's basic-wave configuration.",
    "set_amplitude": "Set the output amplitude in volts peak-to-peak.",
    "set_burst_cycles": "Set the number of cycles emitted in each burst, or continuous output.",
    "set_burst_delay": "Set the delay before a channel's burst starts, in seconds.",
    "set_burst_mode": "Select gated or fixed-cycle burst operation.",
    "set_burst_period": "Set the interval between bursts, in seconds.",
    "set_burst_run_state": "Start or stop burst playback on an SDG1000X Plus channel.",
    "set_burst_state": "Enable or disable burst mode on a channel.",
    "set_burst_trigger_source": "Select the source that triggers a burst.",
    "set_duty_cycle": "Set the waveform duty cycle as a percentage.",
    "set_frequency": "Set the output frequency for a channel.",
    "get_frequency": "Read the output frequency for a channel in hertz.",
    "set_offset": "Set the waveform's DC offset voltage.",
    "set_output": "Enable or disable a channel's output.",
    "set_output_load": "Configure the output load for a channel.",
    "set_phase": "Set the waveform phase for a channel, in degrees.",
    "set_pulse_width": "Set the pulse width using the specified time unit.",
    "set_waveform": "Select the waveform shape for a channel.",
    "sync_phase": "Synchronize the phase of the instrument's channels.",
    "trigger_burst": "Issue a manual trigger to start a burst.",
    "get_amplitude": "Read the channel's output amplitude in volts.",
    "get_burst_cycles": "Read the number of cycles emitted in each burst.",
    "get_burst_delay": "Read the delay before a channel's burst starts, in seconds.",
    "get_burst_mode": "Read the channel's configured burst mode.",
    "get_burst_period": "Read the interval between bursts, in seconds.",
    "get_burst_state": "Check whether burst mode is enabled on a channel.",
    "get_burst_trigger_source": "Read the source configured to trigger a burst.",
    "get_duty_cycle": "Read the waveform's duty cycle as a percentage.",
    "get_offset": "Read the waveform's DC offset voltage.",
    "get_output": "Check whether a channel's output is enabled.",
    "get_output_load": "Read the output load configured for a channel.",
    "get_phase": "Read the waveform phase for a channel, in degrees.",
    "get_pulse_width": "Read the pulse width in seconds.",
    "get_waveform": "Read the waveform shape configured for a channel.",
}
