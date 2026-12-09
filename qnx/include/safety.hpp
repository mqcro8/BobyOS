#pragma once

#include "protocol.hpp"

#include <cstdint>

namespace bobyos {

// Times are LOCAL monotonic milliseconds supplied by the caller. Not wire timestamps.
struct SafetyLimits {
    std::uint64_t sensor_age_ms = 100;
    std::uint64_t request_age_ms = 60;
    std::uint64_t recovery_ms = 500;
    float min_clearance_m = 0.35f;
    float max_linear_mps = 0.5f;
    float max_angular_radps = 1.5f;
};

struct MotionRequest {
    float linear_mps = 0;
    float angular_radps = 0;
};

inline const char* state_name(SafetyState state) {
    switch (state) {
    case SafetyState::SafeStop: return "SAFE_STOP";
    case SafetyState::Ready: return "READY";
    case SafetyState::Active: return "ACTIVE";
    case SafetyState::Fault: return "FAULT";
    }
    return "UNKNOWN";
}

class SafetySupervisor {
public:
    explicit SafetySupervisor(SafetyLimits limits = {}) : limits_(limits) {}

    void set_connected(bool connected) {
        connected_ = connected;
        if (!connected) {
            sensor_seen_ = false;
            request_seen_ = false;
            healthy_since_set_ = false;
            if (state_ == SafetyState::Active || state_ == SafetyState::Ready)
                trip(StopReason::Disconnected);
        }
    }

    void observe_sensor(std::uint64_t now_ms, bool ranges_valid, float front_m) {
        if (sensor_seen_ && now_ms < sensor_at_) {
            trip(StopReason::InvalidInput);
            return;
        }
        sensor_seen_ = true;
        sensor_at_ = now_ms;
        ranges_valid_ = ranges_valid;
        front_m_ = front_m;
    }

    void observe_request(std::uint64_t now_ms, MotionRequest request) {
        if (request_seen_ && now_ms < request_at_) {
            trip(StopReason::InvalidInput);
            return;
        }
        request_seen_ = true;
        request_at_ = now_ms;
        request_ = request;
    }

    void report_deadline_miss() { trip(StopReason::DeadlineMiss); }
    void emergency_stop() { trip(StopReason::EmergencyStop); }

    // Reset never arms motion. A healthy window must elapse before READY.
    void reset() {
        if (state_ != SafetyState::Fault) return;
        state_ = SafetyState::SafeStop;
        reason_ = StopReason::None;
        healthy_since_set_ = false;
        sensor_seen_ = false;
        request_seen_ = false;
    }

    bool arm() {
        if (state_ != SafetyState::Ready) return false;
        state_ = SafetyState::Active;
        return true;
    }

    void tick(std::uint64_t now_ms) {
        if (state_ == SafetyState::Fault) return; // latched until explicit reset
        // A validation window requires continuous observation, not two samples
        // separated by an unobserved gap.
        if (healthy_since_set_ && (!tick_seen_ || now_ms < last_tick_ ||
            now_ms - last_tick_ > limits_.request_age_ms))
            healthy_since_set_ = false;
        last_tick_ = now_ms;
        tick_seen_ = true;
        const StopReason fault = health_fault(now_ms);
        if (fault != StopReason::None) {
            healthy_since_set_ = false;
            if (state_ != SafetyState::SafeStop) trip(fault);
            return;
        }
        if (!healthy_since_set_) {
            healthy_since_ = now_ms;
            healthy_since_set_ = true;
        }
        if (state_ == SafetyState::SafeStop &&
            now_ms - healthy_since_ >= limits_.recovery_ms)
            state_ = SafetyState::Ready;
    }

    MotionRequest authorized_motion() const {
        if (state_ == SafetyState::Active) return request_;
        return {};
    }

    SafetyState state() const { return state_; }
    StopReason reason() const { return reason_; }

private:
    StopReason health_fault(std::uint64_t now_ms) const {
        if (!connected_) return StopReason::Disconnected;
        if (!sensor_seen_ || now_ms < sensor_at_ ||
            now_ms - sensor_at_ > limits_.sensor_age_ms)
            return StopReason::SensorStale;
        if (!ranges_valid_ || !finite(front_m_) || front_m_ < 0)
            return StopReason::InvalidInput;
        if (front_m_ < limits_.min_clearance_m) return StopReason::Obstacle;
        if (!request_seen_ || now_ms < request_at_ ||
            now_ms - request_at_ > limits_.request_age_ms)
            return StopReason::RequestStale;
        if (!finite(request_.linear_mps) || !finite(request_.angular_radps) ||
            request_.linear_mps < 0 || request_.linear_mps > limits_.max_linear_mps ||
            request_.angular_radps < -limits_.max_angular_radps ||
            request_.angular_radps > limits_.max_angular_radps)
            return StopReason::InvalidInput;
        return StopReason::None;
    }

    static bool finite(float x) { return x == x && x <= 3.4028234e38f && x >= -3.4028234e38f; }
    void trip(StopReason why) {
        if (state_ == SafetyState::Fault) return; // preserve first fault
        state_ = SafetyState::Fault;
        reason_ = why;
        healthy_since_set_ = false;
    }

    SafetyLimits limits_;
    SafetyState state_ = SafetyState::SafeStop;
    StopReason reason_ = StopReason::None;
    bool connected_ = false;
    bool sensor_seen_ = false;
    bool request_seen_ = false;
    bool ranges_valid_ = false;
    bool healthy_since_set_ = false;
    bool tick_seen_ = false;
    std::uint64_t sensor_at_ = 0;
    std::uint64_t request_at_ = 0;
    std::uint64_t healthy_since_ = 0;
    std::uint64_t last_tick_ = 0;
    float front_m_ = 0;
    MotionRequest request_;
};
} // namespace bobyos
