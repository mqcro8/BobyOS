#pragma once

#include <cstdint>

// Logical wire definitions only. Do not write these C++ structs to a socket:
// packing, float representation and byte order are specified in docs/protocol.md.
namespace bobyos {
constexpr std::uint8_t kProtocolVersion = 1;
constexpr std::uint32_t kMaxFrameBytes = 256; // excludes 4-byte length prefix

enum class FrameType : std::uint8_t { Sensor = 1, Command = 2 };
enum class SafetyState : std::uint8_t { SafeStop = 0, Ready = 1, Active = 2, Fault = 3 };
enum class StopReason : std::uint8_t {
    None = 0,
    Disconnected = 1,
    SensorStale = 2,
    RequestStale = 3,
    Obstacle = 4,
    DeadlineMiss = 5,
    EmergencyStop = 6,
    InvalidInput = 7,
};

struct SensorFrame {
    std::uint64_t session;
    std::uint64_t sequence;
    float front_m;
    float left_m;
    float right_m;
    float x_m;
    float y_m;
    float heading_rad;
    bool survivor_visible;
    bool ranges_valid;
};

struct MotionCommand {
    std::uint64_t session;
    std::uint64_t sequence;
    std::uint64_t sensor_sequence;
    float linear_mps;
    float angular_radps;
    SafetyState state;
    StopReason reason;
};
} // namespace bobyos
