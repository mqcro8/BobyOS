"""Actuator-side authorization watchdog; never relies on receiving a stop frame."""

import math
from dataclasses import dataclass

from .protocol import SafetyState

AUTHORIZATION_TIMEOUT_S = 0.150


@dataclass
class Actuator:
    session: int = 0
    latest_sensor_sequence: int = 0
    last_command_sequence: int = 0
    sensor_sent_at: float = 0.0
    command_at: float = 0.0
    linear_mps: float = 0.0
    angular_radps: float = 0.0
    connected: bool = False

    def connect(self, session):
        if not isinstance(session, int) or session <= 0 or session >= 2**64:
            raise ValueError("invalid session")
        self.disconnect()
        self.session = session
        self.connected = True

    def disconnect(self):
        self.connected = False
        self.session = 0
        self.latest_sensor_sequence = 0
        self.last_command_sequence = 0
        self.linear_mps = self.angular_radps = 0.0

    def sensor_sent(self, sequence, now):
        if not self.connected or not math.isfinite(now):
            raise ValueError("invalid sensor publication")
        if sequence <= self.latest_sensor_sequence or sequence >= 2**64:
            raise ValueError("sensor sequence must increase")
        self.latest_sensor_sequence = sequence
        self.sensor_sent_at = now

    def accept(self, command, now):
        """Reject stale/mismatched authorizations; non-ACTIVE commands stop."""
        if not self.connected or not math.isfinite(now) or command.session != self.session:
            return False
        if command.sequence <= self.last_command_sequence:
            return False
        if command.sensor_sequence != self.latest_sensor_sequence or (
            now < self.sensor_sent_at or now - self.sensor_sent_at > AUTHORIZATION_TIMEOUT_S
        ):
            return False
        self.last_command_sequence = command.sequence
        self.command_at = now
        if command.state != SafetyState.ACTIVE:
            self.linear_mps = self.angular_radps = 0.0
            return True
        if not (command.reason == 0 and
                math.isfinite(command.linear_mps) and math.isfinite(command.angular_radps)
                and 0 <= command.linear_mps <= 0.5
                and abs(command.angular_radps) <= 1.5):
            return False
        self.linear_mps = command.linear_mps
        self.angular_radps = command.angular_radps
        return True

    def tick(self, now):
        if not self.connected or not math.isfinite(now) or now < self.command_at or (
            now - self.command_at > AUTHORIZATION_TIMEOUT_S
        ):
            self.linear_mps = self.angular_radps = 0.0
