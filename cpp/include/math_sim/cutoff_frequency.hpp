#pragma once

#include <cmath>
#include <stdexcept>

namespace math_sim::signal {

struct CutoffFrequencyResult {
    double resistance_ohm;
    double capacitance_farad;
    double time_constant_seconds;
    double angular_cutoff_rad_per_second;
    double cutoff_hz;
};

inline CutoffFrequencyResult cutoff_frequency(
    double resistance_ohm,
    double capacitance_farad
) {
    if (!std::isfinite(resistance_ohm) || !(resistance_ohm > 0.0)) {
        throw std::invalid_argument(
            "resistance must be a finite value greater than 0"
        );
    }
    if (!std::isfinite(capacitance_farad) || !(capacitance_farad > 0.0)) {
        throw std::invalid_argument(
            "capacitance must be a finite value greater than 0"
        );
    }

    const double tau = resistance_ohm * capacitance_farad;
    if (!std::isfinite(tau) || !(tau > 0.0)) {
        throw std::invalid_argument("time constant is out of range");
    }

    const double omega = 1.0 / tau;
    if (!std::isfinite(omega) || !(omega > 0.0)) {
        throw std::invalid_argument("angular cutoff is out of range");
    }

    const double hz = omega / (2.0 * 3.14159265358979323846);
    if (!std::isfinite(hz) || !(hz > 0.0)) {
        throw std::invalid_argument("cutoff frequency is out of range");
    }
    return {resistance_ohm, capacitance_farad, tau, omega, hz};
}

}  // namespace math_sim::signal
