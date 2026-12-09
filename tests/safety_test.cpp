#include "safety.hpp"

#include <cassert>
#include <limits>

using namespace bobyos;

static void feed(SafetySupervisor& safety, std::uint64_t at,
                 float front = 2.0f, MotionRequest request = {0.2f, 0.0f}) {
    safety.observe_sensor(at, true, front);
    safety.observe_request(at, request);
    safety.tick(at);
}

static void validate_for(SafetySupervisor& safety, std::uint64_t start) {
    for (std::uint64_t at = start; at <= start + 500; at += 20)
        feed(safety, at);
}

int main() {
    SafetySupervisor s;
    assert(s.state() == SafetyState::SafeStop);
    assert(!s.arm());
    assert(s.authorized_motion().linear_mps == 0);
    s.set_connected(true);
    validate_for(s, 0);
    assert(s.state() == SafetyState::Ready);
    assert(s.authorized_motion().linear_mps == 0);
    assert(s.arm());
    assert(s.authorized_motion().linear_mps == 0.2f);
    s.tick(561); // motion request expired before sensor freshness
    assert(s.state() == SafetyState::Fault);
    assert(s.reason() == StopReason::RequestStale);
    assert(s.authorized_motion().linear_mps == 0);
    feed(s, 562);
    assert(s.state() == SafetyState::Fault); // cannot auto-recover
    s.reset();
    assert(!s.arm());
    validate_for(s, 600);
    assert(s.state() == SafetyState::Ready);
    assert(s.arm());
    s.set_connected(false);
    assert(s.reason() == StopReason::Disconnected);
    s.reset();
    s.set_connected(true);
    feed(s, 1200, 0.1f);
    assert(s.state() == SafetyState::SafeStop);
    validate_for(s, 1700);
    assert(s.state() == SafetyState::Ready);
    assert(s.arm());
    s.observe_sensor(2210, true, 0.1f);
    s.tick(2210);
    assert(s.reason() == StopReason::Obstacle);
    s.reset();
    feed(s, 2300, 2.0f, {std::numeric_limits<float>::quiet_NaN(), 0});
    assert(s.state() == SafetyState::SafeStop);
    validate_for(s, 2800);
    assert(s.state() == SafetyState::Ready);
    assert(s.arm());
    s.report_deadline_miss();
    assert(s.reason() == StopReason::DeadlineMiss);
    s.emergency_stop();
    assert(s.reason() == StopReason::DeadlineMiss);
    return 0;
}
