# QNX 8.0 Pi 5 setup and first executable

Current status: QNX SDP and Pi have **not** been installed or tested by this
project. These instructions are the next hardware/VM acceptance gate.

1. In Ubuntu VirtualBox, check `lsb_release -a` and `uname -m`. Confirm the
   Ubuntu version and x86_64 host meet your installed SDP release notes.
   Confirm license deployment in myQNX, available disk space, and Pi hardware
   (Pi 5, power, microSD/card reader, Ethernet, first-boot console access).
2. Install QNX Software Center for Linux and QNX SDP 8.0 package
   `com.qnx.qnx800`, then the target-image package
   `com.qnx.qnx800.quickstart.rpi5`.
3. Use Raspberry Pi Imager with Pi 5 / **Use custom** and the extracted
   QNX Pi 5 `.img` from the SDP `images` directory. Carefully select the
   correct microSD card; decline OS customisation. Check QNX's first-boot
   instructions and firmware prerequisite.
4. Boot the Pi; arrange Ethernet connectivity from both the Ubuntu VM
   (deployment) and the PC (simulator). VirtualBox Bridged Adapter is a
   starting point; record actual IPs rather than committing them to source.
5. In Ubuntu, source the environment script supplied by your installed SDP.
   Confirm `QNX_HOST`, `QNX_TARGET`, and `q++ -V` resolve correctly. From the
   repository root:

   ```sh
   q++ -Vgcc_ntoaarch64le -std=c++17 -I qnx/include \
     qnx/src/smoke.cpp -o bobyos_smoke
   ```

6. Copy `bobyos_smoke` to a writable location on the Pi by an available
   transfer method (e.g. SSH/SCP if enabled on your image), mark executable
   if necessary, and run it on the Pi console. It must print
   `BobyOS QNX smoke: ChannelCreate OK` and `Initial state: SAFE_STOP`.
7. Record the tested SDP/image versions, exact compiler command, transfer
   method, and QNX console output here once verified.

An optional CMake toolchain lives in `qnx/cmake/qnx-toolchain.cmake`. After
sourcing the SDP environment and installing CMake in Ubuntu:

```sh
cmake -S qnx -B build/qnx \
  -DCMAKE_TOOLCHAIN_FILE="$PWD/qnx/cmake/qnx-toolchain.cmake"
cmake --build build/qnx
```

Do not assume QNX target tests run automatically in a cross-compiled CTest
build; they must be transferred/executed on the target. For a local
host-only test of the safety logic, compile `tests/safety_test.cpp` using
the host C++ compiler and the `qnx/include` directory.

If Pi setup blocks progress, use the official QNX 8 QEMU quick-start target,
change the architecture/compiler variant appropriately, and label the target
used in every result.

Official references:

- [QNX Pi Quick Start Target Image installation](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti/install.html)
- [QNX `q++` target variants](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html)

**Unverified items:** host version, image boot, transfer method, CMake
cross-build, IPC test on QNX, scheduling permissions, QNX process startup.
