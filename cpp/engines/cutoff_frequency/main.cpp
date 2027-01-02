#include "math_sim/cutoff_frequency.hpp"

#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

namespace {

struct Options {
    double resistance = 1000.0;
    double capacitance = 1.0e-6;
};

double parse_double(const std::string& text, const char* name) {
    std::size_t consumed = 0;
    const double value = std::stod(text, &consumed);
    if (consumed != text.size()) {
        throw std::invalid_argument(std::string("Invalid number for ") + name + ": " + text);
    }
    return value;
}

Options parse_args(int argc, char* argv[]) {
    Options options;
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--resistance" && i + 1 < argc) {
            options.resistance = parse_double(argv[++i], "resistance");
        } else if (arg == "--capacitance" && i + 1 < argc) {
            options.capacitance = parse_double(argv[++i], "capacitance");
        } else if (arg == "--help") {
            std::cout << "Usage: cutoff_frequency [--resistance OHM] [--capacitance FARAD]\n";
            std::exit(0);
        } else {
            throw std::invalid_argument("Unknown or incomplete argument: " + arg);
        }
    }
    return options;
}

std::string short_number(double value) {
    std::ostringstream stream;
    stream << std::setprecision(10) << value;
    return stream.str();
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        const Options options = parse_args(argc, argv);
        const auto result = math_sim::signal::cutoff_frequency(
            options.resistance,
            options.capacitance
        );

        std::cout << std::setprecision(17)
                  << "{"
                  << "\"simulation\":\"cutoff_frequency\","
                  << "\"resistance\":"
                  << short_number(result.resistance_ohm) << ","
                  << "\"capacitance\":"
                  << short_number(result.capacitance_farad) << ","
                  << "\"time_constant\":" << result.time_constant_seconds << ","
                  << "\"angular_cutoff\":" << result.angular_cutoff_rad_per_second << ","
                  << "\"cutoff_hz\":" << result.cutoff_hz << ","
                  << "\"unit\":\"Hz\","
                  << "\"steps\":["
                  << "{\"id\":\"time_constant\","
                  << "\"formula\":\"tau = R * C\","
                  << "\"substitution\":\"" << short_number(result.resistance_ohm)
                  << " * " << short_number(result.capacitance_farad) << "\","
                  << "\"value\":" << result.time_constant_seconds << ","
                  << "\"unit\":\"s\"},"
                  << "{\"id\":\"angular_cutoff\","
                  << "\"formula\":\"omega_c = 1 / tau\","
                  << "\"substitution\":\"1 / "
                  << short_number(result.time_constant_seconds) << "\","
                  << "\"value\":" << result.angular_cutoff_rad_per_second << ","
                  << "\"unit\":\"rad/s\"},"
                  << "{\"id\":\"cutoff\","
                  << "\"formula\":\"f_c = omega_c / (2 * pi)\","
                  << "\"substitution\":\"" << short_number(result.angular_cutoff_rad_per_second)
                  << " / (2 * pi)\","
                  << "\"value\":" << result.cutoff_hz << ","
                  << "\"unit\":\"Hz\"}"
                  << "]"
                  << "}\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
