"""Unit tests for the cutoff frequency adapter that need no native engine."""

import unittest

from math_sim.engines.cutoff_frequency import _parse_result, cutoff_frequency

_PAYLOAD = {
    "simulation": "cutoff_frequency",
    "resistance": 1000.0,
    "capacitance": 1e-06,
    "time_constant": 0.001,
    "angular_cutoff": 1000.0,
    "cutoff_hz": 159.15494309189535,
    "unit": "Hz",
    "steps": [
        {
            "id": "time_constant",
            "formula": "tau = R * C",
            "substitution": "1000 * 1e-06",
            "value": 0.001,
            "unit": "s",
        },
        {
            "id": "angular_cutoff",
            "formula": "omega_c = 1 / tau",
            "substitution": "1 / 0.001",
            "value": 1000.0,
            "unit": "rad/s",
        },
        {
            "id": "cutoff",
            "formula": "f_c = omega_c / (2 * pi)",
            "substitution": "1000 / (2 * pi)",
            "value": 159.15494309189535,
            "unit": "Hz",
        },
    ],
}


class CutoffFrequencyAdapterTests(unittest.TestCase):
    def test_inputs_are_validated_before_the_engine_runs(self):
        for resistance in (0, -1, float("nan"), float("inf")):
            with self.subTest(resistance=resistance), self.assertRaises(ValueError):
                cutoff_frequency(resistance, 1e-06)
        for capacitance in (0, -1e-06, float("nan"), float("inf")):
            with self.subTest(capacitance=capacitance), self.assertRaises(ValueError):
                cutoff_frequency(1000.0, capacitance)
        for value in ("1000", None, True):
            with self.subTest(value=value), self.assertRaises(TypeError):
                cutoff_frequency(value, 1e-06)
            with (
                self.subTest(value=value, side="capacitance"),
                self.assertRaises(TypeError),
            ):
                cutoff_frequency(1000.0, value)

    def test_payload_is_parsed_into_steps(self):
        result = _parse_result(_PAYLOAD)
        self.assertEqual(result.cutoff_hz, 159.15494309189535)
        self.assertEqual(result.unit, "Hz")
        self.assertEqual(
            [step.id for step in result.steps],
            [
                "time_constant",
                "angular_cutoff",
                "cutoff",
            ],
        )
        self.assertEqual(result.steps[2].unit, "Hz")
        self.assertEqual(result.steps[0].formula, "tau = R * C")

    def test_unexpected_payloads_are_rejected(self):
        for payload in (
            {**_PAYLOAD, "simulation": "other"},
            {**_PAYLOAD, "steps": []},
            {**_PAYLOAD, "steps": [{"id": "cutoff"}]},
            {**_PAYLOAD, "steps": "not a list"},
            {**_PAYLOAD, "cutoff_hz": float("nan")},
            {**_PAYLOAD, "unit": 3},
            {key: value for key, value in _PAYLOAD.items() if key != "cutoff_hz"},
            None,
            [],
        ):
            with self.subTest(payload=payload), self.assertRaises(RuntimeError):
                _parse_result(payload)


if __name__ == "__main__":
    unittest.main()
