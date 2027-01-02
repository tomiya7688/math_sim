#include "math_sim/cutoff_frequency.hpp"

#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {

int failures = 0;

void check(bool condition, const std::string& message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

void check_close(double actual, double expected, const std::string& message) {
    const double tolerance = 1e-12 * std::abs(expected) + 1e-300;
    check(std::abs(actual - expected) <= tolerance, message);
}

template <class Function>
void check_throws(Function&& function, const std::string& message) {
    try {
        function();
    } catch (const std::invalid_argument&) {
        return;
    } catch (...) {
        check(false, message + " (unexpected exception type)");
        return;
    }
    check(false, message + " (no exception)");
}

}  // namespace

int main() {
    const auto typical = math_sim::signal::cutoff_frequency(1000.0, 1.0e-6);
    check_close(typical.time_constant_seconds, 0.001, "time constant for 1k and 1uF");
    check_close(typical.angular_cutoff_rad_per_second, 1000.0, "angular cutoff for 1k and 1uF");
    check_close(
        typical.cutoff_hz,
        1000.0 / (2.0 * 3.14159265358979323846),
        "cutoff frequency for 1k and 1uF"
    );
    check_close(typical.cutoff_hz, 159.15494309189535, "cutoff frequency constant");

    const auto scaled = math_sim::signal::cutoff_frequency(2000.0, 1.0e-6);
    check_close(scaled.cutoff_hz, typical.cutoff_hz / 2.0, "doubling R halves the cutoff");

    const auto small = math_sim::signal::cutoff_frequency(1.0e-3, 1.0e-3);
    check_close(small.cutoff_hz, 1.0 / (2.0 * 3.14159265358979323846 * 1.0e-6), "small RC cutoff");

    check_throws(
        [] { math_sim::signal::cutoff_frequency(0.0, 1.0e-6); },
        "zero resistance is rejected"
    );
    check_throws(
        [] { math_sim::signal::cutoff_frequency(1000.0, -1.0e-6); },
        "negative capacitance is rejected"
    );
    check_throws(
        [] { math_sim::signal::cutoff_frequency(std::nan(""), 1.0e-6); },
        "NaN resistance is rejected"
    );
    check_throws(
        [] { math_sim::signal::cutoff_frequency(1000.0, INFINITY); },
        "infinite capacitance is rejected"
    );

    const auto extreme = math_sim::signal::cutoff_frequency(1.0e300, 1.0e-300);
    check_close(extreme.time_constant_seconds, 1.0, "extreme scale time constant");
    check_close(extreme.angular_cutoff_rad_per_second, 1.0, "extreme scale angular cutoff");
    check_throws(
        [] { math_sim::signal::cutoff_frequency(1.0e300, 1.0e300); },
        "overflowing time constant is rejected"
    );
    check_throws(
        [] { math_sim::signal::cutoff_frequency(1.0e-300, 1.0e-300); },
        "underflowing angular cutoff is rejected"
    );

    if (failures != 0) {
        std::cerr << failures << " checks failed\n";
        return 1;
    }
    std::cout << "cutoff_frequency_test passed\n";
    return 0;
}
