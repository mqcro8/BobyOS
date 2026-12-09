# BobyOS (working title)

## What is it?

BobyOS is a QNX-powered control and safety prototype for a simulated
search-and-rescue rover. Its central goal is reliable behavior under failures.

Basically, the main idea is to develop a robotics platform for a rover that explores dangerous environments, detects possible survivors, and stays safe even when communications, sensors, or navigation processes fail.

The main QNX focus is: Real-time motor control, process isolation, IPC, deadlines, emergency stopping, and fault recovery.

## QNX hackathon category

This project is intended to be submitted to the QNX hackathon to the Robotics and Medical category.

## Current implementation status

**Early prototype; not yet running on QNX.** This repository currently
contains:

- A portable C++17 safety-state implementation in `qnx/include/safety.hpp`
  and a QNX native IPC smoke-test source in `qnx/src/smoke.cpp`.
- A versioned TCP protocol contract (`docs/protocol.md`) and Python
  encoder/decoder (`simulator/protocol.py`).
- A simulator-side fail-closed actuator authorization/watchdog
  (`simulator/robot.py`).
- Host-side safety, protocol, and watchdog tests.

The three native QNX services, rover physics/visualization, cross-language
network integration, fault-injection runner, and target timing evidence are
**still to be built**. No production or safety-certification claim is made.

See [the setup guide](docs/qnx-setup.md) for the immediate Pi 5/QNX acceptance
gate and [the architecture](docs/architecture.md) for the implementation
sequence. The fuller working plan is saved in the OpenCode planning directory.

Run initial host-side checks from the repository root:

```sh
python -m unittest discover -s tests -p "test_*.py" -v
g++ -std=c++17 -I qnx/include tests/safety_test.cpp -o safety_test
./safety_test
```

Use the official QNX 8.0 Raspberry Pi 5 Quick Start Target Image and QNX SDP
8.0 on the Ubuntu development VM. GitHub publication and QNX target
verification remain pending.

## Intended Structure (not necessarily absolute)

```
bobyos/
├── README.md
├── LICENSE
│
├── qnx/
│   ├── CMakeLists.txt
│   ├── include/
│   │   └── protocol.hpp
│   └── src/
│       ├── controller.cpp
│       ├── safety_supervisor.cpp
│       └── transport.cpp
│
├── simulator/
│   ├── main.py
│   ├── world.py
│   ├── robot.py
│   └── faults.py
│
├── tests/
│   └── fault_scenarios.py
│
└── docs/
    ├── architecture.md
    ├── qnx-setup.md
    └── test-results.md
```
