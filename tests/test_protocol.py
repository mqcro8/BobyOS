import math
import struct
import unittest

from simulator.protocol import (
    FrameReader, MotionCommand, SafetyState, SensorFrame, StopReason,
    decode_frame, encode_command, encode_sensor,
)
from simulator.robot import Actuator


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.sensor = SensorFrame(23, 1, 2, 1, 1, 0, 0, 0, False, True)
        self.command = MotionCommand(23, 1, 1, 0.25, 0.5,
                                     SafetyState.ACTIVE, StopReason.NONE)

    def test_round_trip_and_partial_frames(self):
        raw = encode_sensor(self.sensor)
        self.assertEqual(len(raw), 50)  # 4 length + 20 header + 26 sensor
        self.assertEqual(decode_frame(raw), self.sensor)
        reader = FrameReader()
        self.assertEqual(reader.feed(raw[:3]), [])
        self.assertEqual(reader.feed(raw[3:]), [self.sensor])
        self.assertEqual(decode_frame(encode_command(self.command)), self.command)

    def test_malformed_frames(self):
        raw = encode_sensor(self.sensor)
        for invalid in (raw[:-1], raw + b"x", b"\x00\x00\x10\x00",
                        raw[:4] + b"\x02" + raw[5:],
                        raw[:6] + b"\x00\x01" + raw[8:]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    decode_frame(invalid)
        with self.assertRaises(ValueError):
            encode_sensor(SensorFrame(23, 1, math.nan, 1, 1, 0, 0, 0, False, True))
        bad = bytearray(encode_command(self.command))
        bad[-2] = 255
        with self.assertRaises(ValueError):
            decode_frame(bad)
        contradictory = MotionCommand(23, 2, 1, 0.25, 0, SafetyState.FAULT,
                                      StopReason.OBSTACLE)
        with self.assertRaises(ValueError):
            encode_command(contradictory)
        bad = bytearray(encode_command(self.command))
        bad[-1] = StopReason.OBSTACLE
        with self.assertRaises(ValueError):
            decode_frame(bad)
        reader = FrameReader()
        with self.assertRaises(ValueError):
            reader.feed(struct.pack("!I", 257))

    def test_actuator_expiry_and_replay(self):
        motor = Actuator()
        motor.connect(23)
        motor.sensor_sent(1, 10.0)
        self.assertTrue(motor.accept(self.command, 10.02))
        self.assertEqual(motor.linear_mps, 0.25)
        self.assertFalse(motor.accept(self.command, 10.03))
        motor.tick(10.171)
        self.assertEqual(motor.linear_mps, 0)
        motor.sensor_sent(2, 10.2)
        delayed = MotionCommand(23, 2, 1, 0.25, 0.5, SafetyState.ACTIVE, StopReason.NONE)
        self.assertFalse(motor.accept(delayed, 10.21))
        motor.disconnect()
        motor.connect(24)
        motor.sensor_sent(1, 11.0)
        self.assertFalse(motor.accept(self.command, 11.01))
        self.assertEqual(motor.linear_mps, 0)

    def test_stop_is_not_arm(self):
        motor = Actuator()
        motor.connect(23)
        motor.sensor_sent(1, 0.0)
        stopped = MotionCommand(23, 1, 1, 0, 0, SafetyState.FAULT,
                                StopReason.EMERGENCY_STOP)
        self.assertTrue(motor.accept(stopped, 0.01))
        self.assertEqual(motor.linear_mps, 0)


if __name__ == "__main__":
    unittest.main()
