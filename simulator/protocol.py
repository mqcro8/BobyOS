"""BobyOS v1 TCP frames. See docs/protocol.md for the cross-language contract."""

import math
import struct
from dataclasses import dataclass
from enum import IntEnum

VERSION = 1
MAX_FRAME_BYTES = 256
HEADER = struct.Struct("!BBHQQ")
LENGTH = struct.Struct("!I")
SENSOR = struct.Struct("!ffffffBB")
COMMAND = struct.Struct("!QffBB")


class FrameType(IntEnum):
    SENSOR = 1
    COMMAND = 2


class SafetyState(IntEnum):
    SAFE_STOP = 0
    READY = 1
    ACTIVE = 2
    FAULT = 3


class StopReason(IntEnum):
    NONE = 0
    DISCONNECTED = 1
    SENSOR_STALE = 2
    REQUEST_STALE = 3
    OBSTACLE = 4
    DEADLINE_MISS = 5
    EMERGENCY_STOP = 6
    INVALID_INPUT = 7


@dataclass(frozen=True)
class SensorFrame:
    session: int
    sequence: int
    front_m: float
    left_m: float
    right_m: float
    x_m: float
    y_m: float
    heading_rad: float
    survivor_visible: bool
    ranges_valid: bool


@dataclass(frozen=True)
class MotionCommand:
    session: int
    sequence: int
    sensor_sequence: int
    linear_mps: float
    angular_radps: float
    state: SafetyState
    reason: StopReason


def _identifier(value):
    if not isinstance(value, int) or isinstance(value, bool) or not 0 < value < 2**64:
        raise ValueError("session and sequence must be nonzero uint64")


def _numbers(*values):
    if not all(math.isfinite(value) for value in values):
        raise ValueError("nonfinite values are forbidden")


def _frame(kind, session, sequence, payload):
    _identifier(session)
    _identifier(sequence)
    data = HEADER.pack(VERSION, kind, 0, session, sequence) + payload
    if len(data) > MAX_FRAME_BYTES:
        raise ValueError("frame too large")
    return LENGTH.pack(len(data)) + data


def encode_sensor(frame):
    _numbers(frame.front_m, frame.left_m, frame.right_m,
             frame.x_m, frame.y_m, frame.heading_rad)
    if min(frame.front_m, frame.left_m, frame.right_m) < 0:
        raise ValueError("negative range")
    payload = SENSOR.pack(frame.front_m, frame.left_m, frame.right_m,
                          frame.x_m, frame.y_m, frame.heading_rad,
                          int(frame.survivor_visible), int(frame.ranges_valid))
    return _frame(FrameType.SENSOR, frame.session, frame.sequence, payload)


def encode_command(command):
    _identifier(command.sensor_sequence)
    _numbers(command.linear_mps, command.angular_radps)
    if not 0 <= command.linear_mps <= 0.5 or abs(command.angular_radps) > 1.5:
        raise ValueError("velocity outside protocol limits")
    if (command.state == SafetyState.ACTIVE and command.reason != StopReason.NONE) or (
        command.state != SafetyState.ACTIVE and
        (command.linear_mps != 0 or command.angular_radps != 0)
    ):
        raise ValueError("state, reason and velocities disagree")
    payload = COMMAND.pack(command.sensor_sequence, command.linear_mps,
                           command.angular_radps, int(command.state), int(command.reason))
    return _frame(FrameType.COMMAND, command.session, command.sequence, payload)


def decode_frame(data):
    """Decode one complete, length-prefixed frame; never accepts trailing bytes."""
    if len(data) < LENGTH.size:
        raise ValueError("short length prefix")
    (size,) = LENGTH.unpack_from(data)
    if size > MAX_FRAME_BYTES or size < HEADER.size or len(data) != LENGTH.size + size:
        raise ValueError("invalid frame length")
    version, kind, reserved, session, sequence = HEADER.unpack_from(data, LENGTH.size)
    if version != VERSION or reserved != 0:
        raise ValueError("unsupported header")
    _identifier(session)
    _identifier(sequence)
    payload = data[LENGTH.size + HEADER.size:]
    if kind == FrameType.SENSOR and len(payload) == SENSOR.size:
        front, left, right, x, y, heading, survivor, valid = SENSOR.unpack(payload)
        _numbers(front, left, right, x, y, heading)
        if min(front, left, right) < 0 or survivor not in (0, 1) or valid not in (0, 1):
            raise ValueError("invalid sensor values")
        return SensorFrame(session, sequence, front, left, right,
                           x, y, heading, bool(survivor), bool(valid))
    if kind == FrameType.COMMAND and len(payload) == COMMAND.size:
        sensor_sequence, linear, angular, state, reason = COMMAND.unpack(payload)
        _identifier(sensor_sequence)
        _numbers(linear, angular)
        if not 0 <= linear <= 0.5 or abs(angular) > 1.5:
            raise ValueError("invalid command velocity")
        try:
            command = MotionCommand(session, sequence, sensor_sequence, linear, angular,
                                    SafetyState(state), StopReason(reason))
        except ValueError as error:
            raise ValueError("invalid state or reason") from error
        if (command.state == SafetyState.ACTIVE and command.reason != StopReason.NONE) or (
            command.state != SafetyState.ACTIVE and (linear != 0 or angular != 0)
        ):
            raise ValueError("state, reason and velocities disagree")
        return command
    raise ValueError("unknown frame type or payload size")


class FrameReader:
    """Incremental TCP reader with a bounded buffer; feed bytes, retrieve full frames."""

    def __init__(self):
        self._buffer = bytearray()

    def feed(self, data):
        self._buffer.extend(data)
        if len(self._buffer) > MAX_FRAME_BYTES + LENGTH.size:
            raise ValueError("input backlog exceeded")
        frames = []
        while len(self._buffer) >= LENGTH.size:
            (size,) = LENGTH.unpack_from(self._buffer)
            if size < HEADER.size or size > MAX_FRAME_BYTES:
                raise ValueError("invalid frame length")
            if len(self._buffer) < LENGTH.size + size:
                break
            raw = bytes(self._buffer[:LENGTH.size + size])
            del self._buffer[:LENGTH.size + size]
            frames.append(decode_frame(raw))
        return frames
