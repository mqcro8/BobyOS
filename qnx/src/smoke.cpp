#include "safety.hpp"

#include <iostream>

#ifdef __QNXNTO__
#include <sys/neutrino.h>
#endif

int main() {
#ifdef __QNXNTO__
    const int channel = ChannelCreate(0);
    if (channel == -1) {
        std::cerr << "ChannelCreate failed\n";
        return 1;
    }
    std::cout << "BobyOS QNX smoke: ChannelCreate OK (chid=" << channel << ")\n";
    if (ChannelDestroy(channel) == -1) {
        std::cerr << "ChannelDestroy failed\n";
        return 1;
    }
#else
    std::cout << "BobyOS host smoke: QNX IPC not available on this host\n";
#endif
    bobyos::SafetySupervisor supervisor;
    std::cout << "Initial state: " << bobyos::state_name(supervisor.state()) << '\n';
    return supervisor.state() == bobyos::SafetyState::SafeStop ? 0 : 1;
}
