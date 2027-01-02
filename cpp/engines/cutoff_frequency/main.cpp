#include "math_sim/cutoff_frequency.hpp"

#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

namespace {

// {
//   責務: [
//     Options: コマンドラインで指定された回路の定数を保持する
//   ],
//   フィールド: [
//     resistance: 抵抗（オーム）,
//     capacitance: 静電容量（ファラド）
//   ]
// }
struct Options {
    double resistance = 1000.0;
    double capacitance = 1.0e-6;
};

// {
//   責務: [
//     parse_double: 引数の文字列を倍精度へ変換し、末尾の余りを拒否する
//   ],
//   処理: [
//     1: 数値として読める部分を取り出す,
//     2: 読み残しがあれば拒否する,
//     3: 値を返す
//   ],
//   引数: [
//     text: 引数の文字列,
//     name: エラー文言に使う引数名
//   ],
//   戻り値: [
//     value: 変換した倍精度値
//   ],
//   エラー: [
//     解釈できない、または末尾に余りがある場合は invalid_argument
//   ]
// }
double parse_double(const std::string& text, const char* name) {
    std::size_t consumed = 0;
    const double value = std::stod(text, &consumed);
    if (consumed != text.size()) {
        throw std::invalid_argument(std::string("Invalid number for ") + name + ": " + text);
    }
    return value;
}

// {
//   責務: [
//     parse_args: コマンドライン引数を解釈して回路の定数を作る
//   ],
//   処理: [
//     1: 既知のオプションと値を読む,
//     2: --help なら使い方を表示して終える,
//     3: 未知や値の欠けた引数を拒否する
//   ],
//   引数: [
//     argc: 引数の数,
//     argv: 引数の配列
//   ],
//   戻り値: [
//     options: 解釈した回路の定数
//   ],
//   エラー: [
//     未知の引数や値の欠落は invalid_argument
//   ]
// }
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

// {
//   責務: [
//     short_number: JSON の文字列に埋め込む短い数値表記を作る
//   ],
//   処理: [
//     1: 有効桁数を 10 に絞って文字列にする,
//     2: 文字列を返す
//   ],
//   引数: [
//     value: 表記する数値
//   ],
//   戻り値: [
//     text: 短い数値表記
//   ]
// }
std::string short_number(double value) {
    std::ostringstream stream;
    stream << std::setprecision(10) << value;
    return stream.str();
}

}  // namespace

// {
//   責務: [
//     main: 遮断周波数の結果と途中計算を JSON で出力する
//   ],
//   処理: [
//     1: 引数を解釈して遮断周波数を計算する,
//     2: 結果と3段階の途中計算を JSON にする,
//     3: 標準出力へ書く
//   ],
//   引数: [
//     argc: 引数の数,
//     argv: 引数の配列
//   ],
//   戻り値: [
//     status: 成功は 0、失敗は 1
//   ],
//   エラー: [
//     入力や計算の失敗は標準エラーへ理由を書き、1 を返す
//   ]
// }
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
