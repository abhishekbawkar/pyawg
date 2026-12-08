#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar
"""Generate statically typed command methods from per-brand command registries."""

from __future__ import annotations

import argparse
import runpy
from pathlib import Path
import textwrap
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BRANDS = {
    "rigol": (
        "RigolCommands",
        "RigolDG1000Z",
        "pyawg/brands/rigol/commands.py",
    ),
    "siglent": (
        "SiglentCommands",
        "SiglentSDG1000X",
        "pyawg/brands/siglent/commands.py",
    ),
}
OUTPUT_DIR = ROOT / "pyawg" / "_generated"
SUPPORTED_TYPES = {
    "int",
    "float",
    "str",
    "bool",
    "None",
    "Union[float, int]",
    "Union[int, str]",
    "Union[str, int]",
    "Union[float, int, OutputLoad]",
    "Optional[str]",
    "AmplitudeUnit",
    "BurstModeRigol",
    "BurstModeSiglent",
    "BurstTriggerSource",
    "FrequencyUnit",
    "OutputLoad",
    "PulseWidthUnit",
    "WaveformType",
}
ENUM_TYPES = {
    "AmplitudeUnit",
    "BurstModeRigol",
    "BurstModeSiglent",
    "BurstTriggerSource",
    "FrequencyUnit",
    "OutputLoad",
    "PulseWidthUnit",
    "WaveformType",
}
PARAMETER_DESCRIPTIONS = {
    "amplitude": "Signal amplitude, expressed in the selected amplitude unit.",
    "burst_mode": "Burst mode to use.",
    "channel": "Output channel to configure or query (1 or 2).",
    "cycles": "Number of waveform cycles in each burst.",
    "delay": "Delay before the burst starts, in seconds.",
    "duty_cycle": "Waveform duty cycle, as a percentage.",
    "frequency": "Waveform frequency, expressed in the selected frequency unit.",
    "level": "Idle output level: FPT, TOP, CENTER, BOTTOM, or a DAC code.",
    "load": "Output load in ohms, or an OutputLoad enum value.",
    "offset_voltage": "Waveform DC offset, in volts.",
    "parameter": "Name of the field to retrieve from the instrument reply.",
    "period": "Burst repetition period, in seconds.",
    "phase": "Waveform phase, in degrees.",
    "pulse_width": "Pulse width, expressed in the selected time unit.",
    "run": "Whether burst playback should run (True) or stop (False).",
    "state": "Whether the output or burst mode should be enabled (True) or disabled (False).",
    "trigger_source": "Source used to trigger the burst.",
    "unit": "Unit used to interpret the associated value.",
    "waveform_type": "Waveform shape to select.",
}
UNIT_DESCRIPTIONS = {
    "AmplitudeUnit": "Use an AmplitudeUnit member.",
    "FrequencyUnit": "Use HZ, KHZ, or MHZ.",
    "PulseWidthUnit": "Use S, mS, or uS.",
}
ENUM_MEMBER_NAMES = {
    "AmplitudeUnit": "VPP, VRMS, or DBM",
    "BurstModeRigol": "TRIGGERED, INFINITY, or GATED",
    "BurstModeSiglent": "NCYC or GATE",
    "BurstTriggerSource": "INTERNAL, EXTERNAL, or MANUAL",
    "FrequencyUnit": "HZ, KHZ, or MHZ",
    "OutputLoad": "HZ or INF",
    "PulseWidthUnit": "S, mS, or uS",
    "WaveformType": "SINE, SQUARE, RAMP, PULSE, NOISE, or DC",
}
FIELD_PARAMETER_CHOICES = {
    "get_burst_parameter": "state, period, trigger_source, trigger_mode, cycles, delay, mode, or counter",
    "get_channel_wave_parameter": "waveform_type, frequency, period, amplitude, offset, high_level, low_level, phase, duty_cycle, pulse_width, rise, fall, or delay",
}


def _validation_text(command: dict[str, Any], parameter_name: str) -> list[str]:
    descriptions = []
    for rule in command.get("validation", ()):
        if rule["argument"] != parameter_name:
            continue
        kind = rule["type"]
        if kind == "enum_value":
            descriptions.append(
                f"must be {rule['value']} ({rule['enum_type']})"
            )
        elif kind == "enum":
            choices = ENUM_MEMBER_NAMES[rule["enum_type"]]
            descriptions.append(
                f"must be an instance of {rule['enum_type']} ({choices})"
            )
        elif kind == "int_or_inf":
            descriptions.append("must be a positive integer or the literal 'INF'")
        elif kind == "rigol_idle_level":
            descriptions.append("must be a named idle level or an integer from 0 to 16383")
        elif kind == "output_load":
            descriptions.append("must be a numeric load or an OutputLoad enum member")
        elif kind in ("number", "int", "bool", "str_or_int"):
            expected = {
                "number": "a number",
                "int": "an integer",
                "bool": "a bool",
                "str_or_int": "a string or integer",
            }[kind]
            descriptions.append(f"must be {expected}")
        elif kind in ("rigol_amplitude", "siglent_amplitude"):
            descriptions.append("must be within the instrument's supported amplitude range")

        minimum = rule.get("minimum")
        maximum = rule.get("maximum")
        if "maximum_attribute" in rule:
            maximum = "the instrument's MAX_BURST_CYCLES"
        if minimum is not None and maximum is not None:
            left = "greater than" if rule.get("exclusive_minimum") else "at least"
            right = "less than" if rule.get("exclusive_maximum") else "at most"
            descriptions.append(f"must be {left} {minimum} and {right} {maximum}")
        elif minimum is not None:
            comparator = "greater than" if rule.get("exclusive_minimum") else "at least"
            descriptions.append(f"must be {comparator} {minimum}")
        elif maximum is not None:
            comparator = "less than" if rule.get("exclusive_maximum") else "at most"
            descriptions.append(f"must be {comparator} {maximum}")

    if parameter_name == "frequency" and command.get("validator") == "frequency":
        descriptions.append("must be within the instrument's supported frequency range")
    return descriptions


def _parameter_description(command: dict[str, Any], parameter_name: str) -> str:
    description = PARAMETER_DESCRIPTIONS.get(
        parameter_name, f"{parameter_name.replace('_', ' ').capitalize()} value."
    )
    if parameter_name == "channel" and command.get("skip_channel_validation", False):
        description = (
            "Channel number included in the SCPI command; range is not locally validated."
        )
    if parameter_name == "unit":
        unit_type = next(
            parameter_type
            for name, parameter_type, _ in command["parameters"]
            if name == "unit"
        )
        description = UNIT_DESCRIPTIONS.get(unit_type, description)
        if unit_type == "AmplitudeUnit":
            supported_value = next(
                (
                    rule["value"]
                    for rule in command.get("validation", ())
                    if rule["argument"] == "unit" and rule["type"] == "enum_value"
                ),
                None,
            )
            description = (
                f"Amplitude unit. Use {supported_value} only."
                if supported_value is not None
                else f"Amplitude unit: {ENUM_MEMBER_NAMES[unit_type]}."
            )
    if parameter_name == "cycles" and "int_or_inf" in {
        rule["type"] for rule in command.get("validation", ())
    }:
        description = "Number of cycles per burst, or 'INF' for continuous output."
    if parameter_name == "parameter" and command["name"] in FIELD_PARAMETER_CHOICES:
        description += f" Supported values: {FIELD_PARAMETER_CHOICES[command['name']]}."

    validation = (
        []
        if parameter_name == "unit"
        else _validation_text(command, parameter_name)
    )
    if validation:
        validation_text = " and ".join(validation)
        description += " " + validation_text[0].upper() + validation_text[1:] + "."

    defaults = {
        name: default
        for name, _, default in command["parameters"]
        if default is not None
    }
    if parameter_name in defaults:
        description += f" Defaults to {defaults[parameter_name]}."
    return description


def _docstring(command: dict[str, Any], summary: str) -> str:
    lines = [summary, "", "Args:"]
    lines.extend(
        f"    {name}: {_parameter_description(command, name)}"
        for name, _, _ in command["parameters"]
    )
    lines.extend(["", "Returns:"])
    if command["return_type"] == "None":
        lines.append("    None.")
    else:
        return_note = f"{command['return_type']}: Parsed value returned by the instrument."
        if command["return_type"].startswith("Optional["):
            return_note = (
                f"{command['return_type']}: Parsed field value, or None when the reply "
                "does not contain it."
            )
        elif command["return_type"] == "Union[int, str]":
            return_note = "Union[int, str]: Burst cycle count, or 'INF' for continuous output."
        lines.append(f"    {return_note}")

    exceptions = []
    if "channel" in {name for name, _, _ in command["parameters"]} and not command.get(
        "skip_channel_validation", False
    ):
        exceptions.append(
            "InvalidChannelNumber: The channel is not an integer from 1 to 2."
        )
    validation = command.get("validation", ())
    if validation or command.get("validator"):
        exceptions.append("TypeError: An argument has an unsupported type.")
    may_raise_value_error = command.get("validator") is not None or any(
        rule.get("minimum") is not None
        or rule.get("maximum") is not None
        or "maximum_attribute" in rule
        or rule["type"]
        in (
            "enum_value",
            "rigol_idle_level",
            "rigol_amplitude",
            "siglent_amplitude",
        )
        for rule in validation
    )
    if may_raise_value_error:
        value_error = "ValueError: An argument violates its allowed values or range."
        if "siglent_pulse_width" in command.get("preconditions", ()):
            value_error = (
                "ValueError: The pulse width must be shorter than the waveform period."
            )
        exceptions.append(value_error)
    preconditions = set(command.get("preconditions", ()))
    if "siglent_burst_on" in preconditions:
        exceptions.append("RuntimeError: Burst mode is not enabled on the channel.")
    if "siglent_plus" in preconditions:
        exceptions.append("UnsupportedModel: The connected model is not an SDG1000X Plus.")
    if exceptions:
        lines.extend(["", "Raises:"])
        lines.extend(f"    {exception}" for exception in exceptions)

    if preconditions:
        lines.extend(["", "Notes:"])
        if "siglent_burst_on" in preconditions:
            lines.append(
                "    Enable burst with set_burst_state(channel, True) before setting burst parameters."
            )
            lines.append(
                "    Enabling burst resets its parameters to the instrument defaults."
            )
        if "siglent_plus" in preconditions:
            lines.append("    Available only on SDG1000X Plus models.")
        if "siglent_pulse_width" in preconditions:
            lines.append("    The pulse width must be shorter than the current waveform period.")
    lines.extend(["", f"SCPI: {command['operation'].capitalize()} {command['command']}"])
    return "\n".join(lines)


def _render(class_name: str, self_type: str, registry_path: Path) -> str:
    registry = runpy.run_path(str(registry_path))
    commands: tuple[dict[str, Any], ...] = registry["COMMANDS"]
    documentation: dict[str, str] = registry.get("DOCUMENTATION", {})
    command_names = {command["name"] for command in commands}
    if command_names != set(documentation):
        missing = command_names - set(documentation)
        unknown = set(documentation) - command_names
        raise ValueError(
            f"Documentation mismatch in {registry_path}: "
            f"missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    method_names: set[str] = set()
    types = {
        parameter_type
        for command in commands
        for _, parameter_type, _ in command["parameters"]
    }
    types.update(command["return_type"] for command in commands)
    if not types <= SUPPORTED_TYPES:
        raise ValueError(f"Unsupported types in {registry_path}: {types - SUPPORTED_TYPES}")

    typing_names = {
        name
        for name in ("Optional", "Union")
        if any(name in type_name for type_name in types)
    }
    enum_names = {
        enum_name for enum_name in ENUM_TYPES if any(enum_name in type_name for type_name in types)
    }
    enum_names.update(
        command["parser_type"]
        for command in commands
        if command.get("parser_type") is not None
    )

    lines = [
        "# SPDX-License-Identifier: GPL-3.0-or-later",
        "# Copyright (C) 2025 Abhishek Bawkar",
        "# This file is generated by tools/generate_commands.py.",
        "# Do not edit this file directly; update the command registry instead.",
        "from __future__ import annotations",
        "",
        "from typing import TYPE_CHECKING",
    ]
    if typing_names:
        lines.append(f"from typing import {', '.join(sorted(typing_names))}")
    if enum_names:
        lines.append(f"from ..enums import {', '.join(sorted(enum_names))}")
    lines.extend(
        [
            "",
            "if TYPE_CHECKING:",
            f"    from ..{registry_path.parent.name} import {self_type}",
            "",
        ]
    )

    lines.extend(
        [
            "",
            f"class {class_name}:",
            '    """Generated typed command methods for this instrument brand."""',
            "",
        ]
    )

    for command in commands:
        name = command["name"]
        if name in method_names:
            raise ValueError(f"Duplicate command method {name!r} in {registry_path}")
        method_names.add(name)

        parameters = command["parameters"]
        signature = [f"self: {self_type}"]
        for parameter_name, parameter_type, default in parameters:
            parameter = f"{parameter_name}: {parameter_type}"
            if default is not None:
                parameter += f" = {default}"
            signature.append(parameter)
        signature_text = ", ".join(signature)
        return_type = command["return_type"]
        lines.extend(
            [
                f"    def {name}({signature_text}) -> {return_type}:",
            ]
        )
        rendered_docstring = _docstring(command, documentation[name])
        lines.extend(
            [
                '        """',
                *textwrap.indent(rendered_docstring, "        ").splitlines(),
                '        """',
            ]
        )

        forwarded_arguments = ", ".join(
            f"{parameter_name}={parameter_name}"
            for parameter_name, _, _ in parameters
        )
        command_arguments = [
            f'            command={command["command"]!r},',
            f'            operation={command["operation"]!r},',
            f'            parser={command.get("parser")!r},',
            f'            parser_type={command.get("parser_type")},',
            f'            parser_values={command.get("parser_values", {})!r},',
            f'            validator={command.get("validator")!r},',
            f'            validation={command.get("validation", ())!r},',
            f'            transform={command.get("transform")!r},',
            f'            parser_key={command.get("parser_key")!r},',
            f'            parser_unit={command.get("parser_unit")!r},',
            f'            enum_arguments={command.get("enum_arguments", ())!r},',
            f'            preconditions={command.get("preconditions", ())!r},',
            f'            value_maps={command.get("value_maps", {})!r},',
            f'            boolean_formats={command.get("boolean_formats", {})!r},',
            f'            normalizers={command.get("normalizers", ())!r},',
            f'            unit_conversions={command.get("unit_conversions", {})!r},',
            f'            parser_parameter_map={command.get("parser_parameter_map", {})!r},',
            f'            skip_channel_validation={command.get("skip_channel_validation", False)!r},',
        ]
        return_keyword = "return " if return_type != "None" else ""
        lines.extend(
            [
                f"        {return_keyword}self._execute_typed_command(",
                *command_arguments,
                f"            {forwarded_arguments},",
                "        )",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def generate(check: bool = False) -> list[Path]:
    mismatches: list[Path] = []
    OUTPUT_DIR.mkdir(exist_ok=True)
    for brand, (class_name, self_type, registry_relative_path) in BRANDS.items():
        registry_path = ROOT / registry_relative_path
        output_path = OUTPUT_DIR / f"{brand}_commands.py"
        content = _render(class_name, self_type, registry_path)
        if check:
            if not output_path.is_file() or output_path.read_text(encoding="utf-8") != content:
                mismatches.append(output_path)
        else:
            output_path.write_text(content, encoding="utf-8")
            print(f"Wrote {output_path.relative_to(ROOT)}")
    return mismatches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if generated files differ from the command registries",
    )
    args = parser.parse_args()
    mismatches = generate(check=args.check)
    if mismatches:
        for path in mismatches:
            print(f"Generated file is out of date: {path.relative_to(ROOT)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
