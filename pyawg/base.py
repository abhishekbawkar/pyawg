# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2025 Abhishek Bawkar
# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import logging
import time
from enum import Enum
from typing import Any, Union

import vxi11
from abc import ABC, abstractmethod

from .enums import (
    AmplitudeUnit,
    BurstModeRigol,
    BurstModeSiglent,
    BurstTriggerSource,
    FrequencyUnit,
    OutputLoad,
    PulseWidthUnit,
    WaveformType,
)
from .exceptions import *

_COMMAND_ENUM_TYPES = {
    "AmplitudeUnit": AmplitudeUnit,
    "BurstModeRigol": BurstModeRigol,
    "BurstModeSiglent": BurstModeSiglent,
    "BurstTriggerSource": BurstTriggerSource,
    "FrequencyUnit": FrequencyUnit,
    "OutputLoad": OutputLoad,
    "PulseWidthUnit": PulseWidthUnit,
    "WaveformType": WaveformType,
}


class AWG(ABC):
    """
    An Abstract Base Class to represent an Arbitrary Waveform Generator (AWG) device.

    Attributes:
        ip_addr : str
            The IP address of the AWG device.
        device : Union[vxi11.Instrument, None]
            The VXI-11 instrument instance representing the AWG device.
        manufacturer : str
            The manufacturer of the AWG device.
        model : str
            The model of the AWG device.
        serial_number : str
            The serial number of the AWG device.
        fw_version : str
            The firmware version of the AWG device.

    Methods:
        __init__(self, ip_addr: str):
            Initializes the AWG device with the given IP address.
        __str__(self):
            Returns a JSON string representation of the AWG device details.
        close(self):
            Closes the connection to the AWG device.
        get_id(self) -> str:
            Queries the AWG device for its identification string.
        query(self, command):
            Sends a query command to the AWG device and returns the response.
        write(self, command):
            Sends a command to the AWG device.

    """

    ip_addr: str
    device: Union[vxi11.Instrument, None]
    manufacturer: str
    model: str
    serial_number: str
    fw_version: str
    MAX_CHANNELS: int
    MAX_FREQUENCY: Union[float, int]
    MIN_FREQUENCY: Union[float, int]
    MAX_AMPLITUDE: Union[float, int]
    MIN_AMPLITUDE: Union[float, int]

    def __init__(self: AWG, ip_addr: str):
        """
        Initialize the Arbitrary Waveform Generator (AWG) with the given IP address.

        Args:
            ip_addr (str): The IP address of the AWG device.

        Attributes:
            ip_addr (str): The IP address of the AWG device.
            device (vxi11.Instrument or None): The instrument object representing the AWG device.
            manufacturer (str): The manufacturer of the AWG device.
            model (str): The model of the AWG device.
            serial_number (str): The serial number of the AWG device.
            fw_version (str): The firmware version of the AWG device.

        Raises:
            Exception: If the connection to the AWG device fails.

        """
        self.ip_addr = ip_addr
        self.device = None
        try:
            self.device = vxi11.Instrument(ip_addr)
            self.device.clear()
            logging.debug(f"Connected to AWG at {ip_addr}")

            self.manufacturer, self.model, self.serial_number, self.fw_version = (
                self.get_id().strip().split(",")
            )
        except Exception as e:
            logging.error(f"Failed to connect to AWG at {ip_addr}: {e}")
            raise

    def __str__(self: AWG) -> str:
        """
        Returns a JSON string representation of the object with the following attributes:

        - manufacturer: The manufacturer of the device.
        - model: The model of the device.
        - serial_number: The serial number of the device.
        - fw_version: The firmware version of the device.

        The JSON string is formatted with an indentation of 2 spaces.

        Returns:
            str: A JSON string representation of the object.
        """
        return json.dumps(
            dict(
                manufacturer=self.manufacturer,
                model=self.model,
                serial_number=self.serial_number,
                fw_version=self.fw_version,
            ),
            indent=2,
        )

    def _validate_amplitude(self: AWG, amplitude: Union[float, int]) -> None:
        """
        Validates the amplitude value to ensure it is within the supported range.

        Args:
            amplitude (float or int): The amplitude value to be validated.

        Raises:
            TypeError: If the amplitude value is not of valid datatype (float or int).
            ValueError: If the amplitude value is not within the supported range.
        """
        if (type(amplitude) is not int) and (type(amplitude) is not float):
            raise TypeError(
                f"'amplitude' must be float or int; received {type(amplitude)}"
            )
        if not self.MIN_AMPLITUDE <= amplitude <= self.MAX_AMPLITUDE:
            raise ValueError(f"'amplitude' must be between -/+ 10")

    def _validate_channel(self: AWG, channel: int) -> None:
        """
        Validates the channel number to ensure it is within the supported range.

        Args:
            channel (int): The channel number to be validated.

        Raises:
            InvalidChannelNumber: If the channel number is not valid or not within the supported range.
        """
        if (type(channel) is not int) or (not 1 <= channel <= self.MAX_CHANNELS):
            raise InvalidChannelNumber(channel)

    def _validate_frequency(self: AWG, frequency: Union[float, int]) -> None:
        """
        Validates the frequency value to ensure it is within the supported range.

        Args:
            frequency (float or int): The frequency value to be validated.

        Raises:
            TypeError: If the frequency value is not of valid datatype (float or int).
            ValueError: If the frequency value is not within the supported range.
        """
        if (type(frequency) is not int) and (type(frequency) is not float):
            raise TypeError(
                f"'frequency' must be float or int; received {type(frequency)}"
            )
        if not self.MIN_FREQUENCY <= frequency <= self.MAX_FREQUENCY:
            raise ValueError(
                f"'frequency' must be between {self.MIN_FREQUENCY} and {self.MAX_FREQUENCY}"
            )

    def _execute_typed_command(
        self: AWG,
        *,
        command: str,
        operation: str,
        parser: Union[str, None],
        parser_type: Any,
        parser_values: dict[str, str],
        validator: Union[str, None],
        validation: tuple[dict[str, Any], ...],
        transform: Union[str, None],
        parser_key: Union[str, None],
        parser_unit: Union[str, None],
        enum_arguments: tuple[str, ...],
        preconditions: tuple[str, ...],
        value_maps: dict[str, dict[str, str]],
        boolean_formats: dict[str, tuple[str, str]],
        normalizers: tuple[str, ...],
        unit_conversions: dict[str, dict[str, Any]],
        parser_parameter_map: dict[str, str],
        skip_channel_validation: bool,
        **arguments: Any,
    ) -> Any:
        if "channel" in arguments and not skip_channel_validation:
            self._validate_channel(arguments["channel"])

        if validator == "frequency":
            frequency = arguments["frequency"]
            unit = arguments["unit"]
            self._validate_frequency(frequency)
            if not isinstance(unit, FrequencyUnit):
                raise TypeError("'unit' must be an instance of FrequencyUnit")

            multiplier = {
                FrequencyUnit.HZ: 1,
                FrequencyUnit.KHZ: 1_000,
                FrequencyUnit.MHZ: 1_000_000,
            }[unit]
            frequency_hz = frequency * multiplier
            self._validate_frequency(frequency_hz)
            if transform == "frequency_hz":
                arguments["frequency_hz"] = frequency_hz
            elif transform is not None:
                raise ValueError(f"Unsupported command transform: {transform}")
        elif validator is not None:
            raise ValueError(f"Unsupported command validator: {validator}")

        for rule in validation:
            argument_name = rule["argument"]
            value = arguments[argument_name]
            conditions = rule.get("when", {})
            if any(
                (arguments[name].value if isinstance(arguments[name], Enum) else arguments[name])
                != expected
                for name, expected in conditions.items()
            ):
                continue
            kind = rule["type"]
            valid = True
            if kind == "number":
                valid = (
                    type(value) in (int, float)
                    if rule.get("strict", False)
                    else isinstance(value, (int, float))
                )
            elif kind == "int":
                valid = type(value) is int
            elif kind == "bool":
                valid = type(value) is bool
            elif kind == "str_or_int":
                valid = type(value) in (str, int)
            elif kind == "int_or_inf":
                valid = type(value) is int or value == "INF"
            elif kind == "enum":
                enum_type = _COMMAND_ENUM_TYPES[rule["enum_type"]]
                valid = isinstance(value, enum_type)
            elif kind == "enum_value":
                enum_type = _COMMAND_ENUM_TYPES[rule["enum_type"]]
                if not isinstance(value, enum_type):
                    raise TypeError(
                        f"'{argument_name}' must be an instance of {enum_type.__name__}; "
                        f"received {type(value)}"
                    )
                if value.value != rule["value"]:
                    raise ValueError(
                        f"'{argument_name}' must be {rule['value']}; received {value.value}"
                    )
            elif kind == "output_load":
                valid = isinstance(value, (int, float, OutputLoad))
            elif kind == "rigol_idle_level":
                if isinstance(value, str):
                    if value.upper() not in rule["values"]:
                        raise ValueError(
                            f"'{argument_name}' must be one of {rule['values']} or "
                            f"{rule['minimum']}..{rule['maximum']}; received {value}"
                        )
                elif type(value) is int:
                    if not rule["minimum"] <= value <= rule["maximum"]:
                        raise ValueError(
                            f"'{argument_name}' must be between {rule['minimum']} "
                            f"and {rule['maximum']}; received {value}"
                        )
                else:
                    raise TypeError(
                        f"'{argument_name}' must be str or int; received {type(value)}"
                    )
            elif kind == "rigol_amplitude":
                if type(value) not in (int, float):
                    raise TypeError(
                        f"'{argument_name}' must be float or int; received {type(value)}"
                    )
                maximum = float(
                    self.query(rule["maximum_query"].format(**arguments))
                )
                minimum = float(
                    self.query(rule["minimum_query"].format(**arguments))
                )
                if not minimum <= value <= maximum:
                    raise ValueError(
                        f"'{argument_name}' must be between {minimum} and {maximum} "
                        "with the current load and frequency"
                    )
            elif kind == "siglent_amplitude":
                if type(value) not in (int, float):
                    raise TypeError(
                        f"'{argument_name}' must be float or int; received {type(value)}"
                    )
                if not self.MIN_AMPLITUDE <= value <= self.MAX_AMPLITUDE:
                    raise ValueError(
                        f"'{argument_name}' must be between {self.MIN_AMPLITUDE} and "
                        f"{self.MAX_AMPLITUDE} Vpp"
                    )
            else:
                raise ValueError(f"Unsupported typed-command validation: {kind}")

            if not valid:
                expected = rule.get("expected", kind)
                raise TypeError(
                    f"'{argument_name}' must be {expected}; received {type(value)}"
                )

            if isinstance(value, (int, float)):
                minimum = rule.get("minimum")
                maximum = rule.get("maximum")
                if "maximum_attribute" in rule:
                    maximum = getattr(self, rule["maximum_attribute"])
                if minimum is not None and (
                    value <= minimum if rule.get("exclusive_minimum") else value < minimum
                ):
                    comparator = "greater than" if rule.get("exclusive_minimum") else "at least"
                    raise ValueError(
                        f"'{argument_name}' must be {comparator} {minimum}; received {value}"
                    )
                if maximum is not None and (
                    value >= maximum if rule.get("exclusive_maximum") else value > maximum
                ):
                    comparator = "less than" if rule.get("exclusive_maximum") else "at most"
                    raise ValueError(
                        f"'{argument_name}' must be {comparator} {maximum}; received {value}"
                    )

        for argument_name in normalizers:
            arguments[argument_name] = arguments[argument_name].upper()
        for argument_name, factors in unit_conversions.items():
            unit = arguments[factors["unit"]]
            if not isinstance(unit, Enum):
                raise TypeError(f"'{factors['unit']}' must be an enum")
            arguments[argument_name] *= factors["values"][unit.value]

        if "siglent_burst_on" in preconditions:
            burst_state = self._parse_siglent_reply(
                self.query(f"C{arguments['channel']}:BTWV?")
            ).get("STATE")
            if burst_state != "ON":
                raise RuntimeError(
                    f"Burst is OFF on channel {arguments['channel']}; call "
                    f"set_burst_state({arguments['channel']}, True) before setting burst parameters"
                )
        if "siglent_plus" in preconditions and "Plus" not in self.model:
            raise UnsupportedModel(self.model, "Burst playback status (RSTAT)")
        if "siglent_pulse_width" in preconditions:
            response = self.query(f"C{arguments['channel']}:BSWV?")
            period = self._parse_siglent_reply(response).get("PERI")
            if period is not None:
                if period.endswith("S"):
                    period = period[:-1]
                period_seconds = float(period)
                if arguments["pulse_width"] >= period_seconds:
                    raise ValueError(
                        f"'pulse_width' {arguments['pulse_width']}s must be shorter than the period {period}"
                    )

        format_arguments = dict(arguments)
        for argument_name in enum_arguments:
            value = format_arguments[argument_name]
            if not isinstance(value, Enum):
                raise TypeError(
                    f"'{argument_name}' must be an enum; received {type(value)}"
                )
            format_arguments[argument_name] = value.value
        for argument_name, values in value_maps.items():
            value = format_arguments[argument_name]
            key = value.value if isinstance(value, Enum) else str(value)
            format_arguments[argument_name] = values.get(key, key)
        for argument_name, (false_value, true_value) in boolean_formats.items():
            value = format_arguments[argument_name]
            if type(value) is not bool:
                raise TypeError(f"'{argument_name}' must be bool; received {type(value)}")
            format_arguments[argument_name] = true_value if value else false_value

        formatted_command = command.format(**format_arguments)
        if operation == "write":
            self.write(formatted_command)
            return None
        if operation != "query":
            raise ValueError(f"Unsupported command operation: {operation}")

        response = self.query(formatted_command)
        if parser == "float":
            return float(response)
        if parser == "int":
            return int(response)
        if parser == "str":
            return response.strip()
        if parser == "bool":
            return self._parse_bool(response)
        if parser == "enum":
            return self._parse_enum(response, parser_type, parser_values)
        if parser == "siglent_field_float":
            value = self._siglent_field(response, parser_key)
            if parser_unit and value.endswith(parser_unit):
                value = value[: -len(parser_unit)]
            return float(value)
        if parser == "siglent_field_bool":
            return self._parse_bool(self._siglent_field(response, parser_key))
        if parser == "siglent_field_int":
            value = self._siglent_field(response, parser_key)
            if value.upper() == "INF":
                return value.upper()
            return int(float(value))
        if parser == "siglent_field_enum":
            value = self._siglent_field(response, parser_key)
            return self._parse_enum(value, parser_type, parser_values)
        if parser == "siglent_field_by_parameter":
            parameter = arguments["parameter"]
            try:
                key = parser_parameter_map[parameter]
            except KeyError:
                raise KeyError(parameter) from None
            return self._parse_siglent_reply(response).get(key)
        if parser == "siglent_output_bool":
            value = response.split(" ", 1)[-1].split(",", 1)[0]
            return self._parse_bool(value)
        if parser == "siglent_output_load":
            try:
                value = response.split("LOAD,", 1)[1].split(",", 1)[0]
            except IndexError as error:
                raise ValueError(
                    f"Query response does not contain output load: {response!r}"
                ) from error
            if value.upper() in ("HZ", "INF"):
                return OutputLoad.HZ
            return float(value)
        if parser == "rigol_output_load":
            value = float(response)
            if value >= 1e30:
                return OutputLoad.INF
            return value
        if parser == "int_or_inf":
            value = response.strip().upper()
            return value if value == "INF" else int(float(value))
        if parser == "int_or_str":
            value = response.strip()
            try:
                return int(value)
            except ValueError:
                return value
        raise ValueError(f"Unsupported command response parser: {parser}")

    @staticmethod
    def _parse_bool(response: str) -> bool:
        value = response.strip().upper()
        if value in ("ON", "1"):
            return True
        if value in ("OFF", "0"):
            return False
        raise ValueError(f"Expected ON/OFF or 1/0 response, received {response!r}")

    @staticmethod
    def _parse_enum(response: str, enum_type: Any, values: dict[str, str]) -> Any:
        value = response.strip().upper()
        member = values.get(value, value)
        try:
            if member in enum_type.__members__:
                return enum_type[member]
            return enum_type(member)
        except (AttributeError, KeyError, ValueError, TypeError) as error:
            raise ValueError(
                f"Cannot parse {response!r} as {getattr(enum_type, '__name__', enum_type)}"
            ) from error

    def _siglent_field(self, response: str, key: Union[str, None]) -> str:
        if key is None:
            raise ValueError("Siglent field parsers require a key")
        value = self._parse_siglent_reply(response).get(key)
        if value is None:
            raise ValueError(
                f"Query response does not contain the {key} field: {response!r}"
            )
        return value

    @staticmethod
    def _parse_siglent_reply(response: str) -> dict[str, str]:
        parts = response.strip().strip("'").split(" ", 1)[-1].split(",")
        values = {}
        index = 0
        while index < len(parts) - 1:
            if parts[index] == "CARR":
                break
            values[parts[index]] = parts[index + 1]
            index += 2
        return values

    def close(self: AWG) -> None:
        """
        Closes the connection to the AWG device.

        This method attempts to close the connection to the Arbitrary Waveform Generator (AWG) device.
        If the connection is successfully closed, a debug message is logged. If an error occurs during
        the process, an error message is logged with the exception details.

        Raises:
            Exception: If there is an issue closing the connection to the AWG device.
        """
        try:
            self.device.close()
            logging.debug("Disconnected from AWG")
        except Exception as e:
            logging.error(f"Failed to disconnect from AWG: {e}")

    def get_id(self: AWG) -> str:
        """
        Retrieves the identification string of the device.

        Returns:
            str: The identification string of the device.
        """
        return self.query("*IDN?")

    def query(self: AWG, command: str) -> str:
        """
        Sends a query command to the device and returns the response.

        Args:
            command (str): The command to be sent to the device.

        Returns:
            str: The response received from the device.

        Raises:
            Exception: If there is an error in sending the query or receiving the response.
        """
        try:
            response = self.device.ask(command)
            logging.debug(f"Sent query: {command}, Received: {response}")
            return response
        except Exception as e:
            logging.error(f"Failed to query command: {e}")
            raise

    def reset(self: AWG) -> None:
        """
        Sends a query command to the device and returns the response.

        Raises:
            Exception: If there is an error in sending the query or receiving the response.
        """
        try:
            response = self.device.write("*RST")
        except Exception as e:
            logging.error(f"Failed to reset the instrument: {e}")
            raise

    @abstractmethod
    def set_amplitude(
        self: AWG, channel, amplitude: float, unit: AmplitudeUnit = AmplitudeUnit.VPP
    ) -> None:
        """Sets the amplitude for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_delay(self: AWG, channel: int, delay: Union[float, int]) -> None:
        """Sets the burst dealy for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_cycles(self: AWG, channel: int, cycles: int) -> None:
        """Set the number of cycles of the N cycle burst of the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_mode(
        self: AWG, channel: int, mode: Union[BurstModeRigol, BurstModeSiglent]
    ) -> None:
        """Sets the burst mode for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_period(self: AWG, channel: int, period: Union[float, int]) -> None:
        """Sets the burst period for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_state(self: AWG, channel: int, state: bool) -> None:
        """Sets the state for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_burst_trigger_source(
        self: AWG, channel: int, trigger_source: BurstTriggerSource
    ) -> None:
        """Sets the burst trigger source for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_duty_cycle(self: AWG, channel: int, duty_cycle: Union[float, int]) -> None:
        """Sets the duty cycle for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_frequency(
        self: AWG,
        channel: int,
        frequency: float,
        unit: FrequencyUnit = FrequencyUnit.HZ,
    ) -> None:
        """Sets the frequency for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_offset(self: AWG, channel: int, offset_voltage: Union[float, int]) -> None:
        """Sets the offset voltage for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_output(self: AWG, channel: int, state: bool) -> None:
        """Sets the output state of the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_output_load(
        self: AWG, channel: int, load: Union[float, int, OutputLoad]
    ) -> None:
        """Sets the output load for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_phase(self: AWG, channel: int, phase: Union[float, int]) -> None:
        """Sets the phase for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_pulse_width(
        self: AWG, channel: int, pulse_width: Union[float, int], unit: PulseWidthUnit
    ) -> None:
        """Sets the pulse width for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def set_waveform(self: AWG, channel: int, waveform_type: WaveformType) -> None:
        """Sets the waveform type for the specified channel."""
        raise NotImplementedError

    @abstractmethod
    def sync_phase(self: AWG, channel: int) -> None:
        """Synchronizes the phase of the specified channel with the other channel."""
        raise NotImplementedError

    @abstractmethod
    def trigger_burst(self: AWG, channel: int) -> None:
        """Triggers a burst on the specified channel."""
        raise NotImplementedError

    def write(self: AWG, command: str) -> None:
        """
        Sends a command to the device.

        Args:
            command (str): The command string to be sent to the device.

        Raises:
            Exception: If there is an error while writing the command to the device.
        """
        try:
            self.device.write(command)
            logging.debug(f"Sent command: {command}")
            time.sleep(0.25)
        except Exception as e:
            logging.error(f"Failed to write command: {e}")
            raise
