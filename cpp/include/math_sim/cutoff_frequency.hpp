#pragma once

#include <cmath>
#include <stdexcept>

namespace math_sim::signal {

// {
//   責務: [
//     CutoffFrequencyResult: RC 回路の時定数と遮断周波数を保持する
//   ],
//   フィールド: [
//     resistance_ohm: 抵抗（オーム）,
//     capacitance_farad: 静電容量（ファラド）,
//     time_constant_seconds: 時定数（秒）,
//     angular_cutoff_rad_per_second: 角周波数（rad/s）,
//     cutoff_hz: 遮断周波数（Hz）
//   ]
// }
struct CutoffFrequencyResult {
    double resistance_ohm;
    double capacitance_farad;
    double time_constant_seconds;
    double angular_cutoff_rad_per_second;
    double cutoff_hz;
};

// {
//   責務: [
//     cutoff_frequency: RC 回路の時定数・角周波数・遮断周波数を計算する
//   ],
//   処理: [
//     1: 抵抗と静電容量が正の有限値か確認する,
//     2: 時定数と角周波数を計算して範囲を確認する,
//     3: 遮断周波数を計算して返す
//   ],
//   引数: [
//     resistance_ohm: 抵抗（オーム）,
//     capacitance_farad: 静電容量（ファラド）
//   ],
//   戻り値: [
//     result: 途中計算に使う値と遮断周波数
//   ],
//   エラー: [
//     入力が正の有限値でない、または計算結果が範囲外なら invalid_argument
//   ]
// }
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
