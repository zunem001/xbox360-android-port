// Optional execution check for the two outputs of probe.py on a compatible SDK.
#include "ppc_test_decls.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>

static int run_probe() {
    constexpr std::size_t base = 0x10000;
    alignas(64) static std::array<std::uint8_t, base + 64> ram{};
    PPCContext cpu{};
    cpu.r4.u64 = 31;
    step_82010000(cpu, ram.data());
    if (cpu.r3.u64 != 42) {
        std::puts("FAIL register result");
        return 1;
    }

    constexpr std::array<std::uint8_t, 4> bytes{0x01, 0x23, 0x45, 0x67};
    std::copy(bytes.begin(), bytes.end(), ram.begin() + base);
    static auto expected = ram;
    std::copy(bytes.begin(), bytes.end(), expected.begin() + base + 8);
    cpu.r4.u64 = base;
    word_82010000(cpu, ram.data());
    if (cpu.r3.u64 != 0x01234567 || ram != expected) {
        std::puts("FAIL word load, store or adjacent memory");
        return 2;
    }
    std::puts("PASS register arithmetic, big-endian load, store and neighboring bytes");
    return 0;
}

#ifdef PORT_PROBE_ACTIVITY
#include <android/log.h>
#include <android/native_activity.h>

extern "C" __attribute__((visibility("default")))
void ANativeActivity_onCreate(ANativeActivity* activity, void*, size_t) {
    const int rc = run_probe();
    __android_log_print(ANDROID_LOG_INFO, "PortProbe", "PPC fixtures %s result=%d",
                        rc == 0 ? "PASS" : "FAIL", rc);
    ANativeActivity_finish(activity);
}
#else
int main() { return run_probe(); }
#endif
