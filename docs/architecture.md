# Architecture and safety boundary

Target: QNX 8.0 on a Raspberry Pi 5; Ubuntu VM cross-compiles; a Windows
or Ubuntu PC runs the simulated rover. QEMU may be used if the Pi is not
available. The three QNX processes described below are **planned**; only the
portable safety logic, protocol contract, and `bobyos_smoke` source exist today.

```text
simulator --sensor frames--> transport --latest sensor--> controller
             |                  |                         |
             |                  +--sensor/health-----------+--request--+
             |                                                       |
             +<--authorized commands-- transport <-- safety supervisor
```

- **Controller:** 20 ms periodic loop; bounded navigation request; no motor
  authority. Record release jitter and runtime on QNX.
- **Safety supervisor:** periodic independent 10 ms health checks, finite
  velocity/clearance checks, deadline reports, and state transitions.
  Supervisor-only motion authorization. The current `safety.hpp` implements
  state/policy, not the process or IPC loop.
- **Transport:** nonblocking or bounded socket service, framing and input
  validation, QNX IPC, disconnection reporting; never block controller on
  network activity.
- **Simulator:** differential-drive physics, sensors, mission markers,
  rendering/headless tests, and local actuator watchdog. The current
  `simulator/robot.py` implements only the watchdog/authorization endpoint,
  not physical motion or rendering yet.

The supervisor starts in SAFE_STOP. Continuous healthy inputs over a
validation window allow READY; explicit arm permits ACTIVE. Faults latch,
stop motion, and require reset, revalidation, and separate re-arm. Missing
controller/sensor messages must be detected by timed supervisor checks even
if the sender hangs. Network or supervisor death also stops motion through
simulator-side expiry; an explicit stop packet cannot be assumed to arrive.

`SafetyLimits` in `qnx/include/safety.hpp` contain provisional thresholds,
not a timing guarantee. Target timing, permission/priority behavior, and
simulated stopping distances need measurement.

### Build gates

1. QNX SDP image + cross-compiled smoke executable actually run on the Pi.
2. QNX socket + native IPC + fail-closed supervisor integrated with simulator.
3. 50 Hz controller, navigation, survivor event.
4. Scripted failures and recovery measured on target.

Host-only tests are evidence of logic, **not** evidence of meeting QNX timing
or hackathon execution requirements.
