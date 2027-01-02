"""Headless tests for the cutoff frequency view."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from math_sim.engines.cutoff_frequency import CutoffFrequencyResult, CutoffStep
from math_sim.ui.cutoff_frequency_page import CutoffFrequencyPage

_RESULT = CutoffFrequencyResult(
    resistance=1000.0,
    capacitance=1.0e-6,
    time_constant=0.001,
    angular_cutoff=1000.0,
    cutoff_hz=159.15494309189535,
    unit="Hz",
    steps=(
        CutoffStep("time_constant", "tau = R * C", "1000 * 1e-06", 0.001, "s"),
        CutoffStep("angular_cutoff", "omega_c = 1 / tau", "1 / 0.001", 1000.0, "rad/s"),
        CutoffStep(
            "cutoff",
            "f_c = omega_c / (2 * pi)",
            "1000 / (2 * pi)",
            159.15494309189535,
            "Hz",
        ),
    ),
)


class CutoffFrequencyPageTests(unittest.TestCase):
    def make_page(self, resistance="1000", capacitance="0.000001"):
        page = SimpleNamespace(
            resistance=Mock(),
            capacitance=Mock(),
            output=Mock(),
            result=None,
            _calculator=Mock(return_value=_RESULT),
        )
        page.resistance.get.return_value = resistance
        page.capacitance.get.return_value = capacitance
        return page

    def rendered(self, page):
        return page.output.configure.call_args.kwargs["text"]

    def test_run_shows_the_result_and_steps(self):
        page = self.make_page()
        CutoffFrequencyPage.run(page)
        text = self.rendered(page)
        self.assertIn("f_c = 159.155 Hz", text)
        self.assertIn("tau = 0.001 s", text)
        self.assertIn("omega_c = 1000 rad/s", text)
        self.assertIn("f_c = omega_c / (2 * pi): 1000 / (2 * pi)", text)
        page._calculator.assert_called_once_with(1000.0, 1e-06)
        self.assertIs(page.result, _RESULT)

    def test_non_numeric_input_is_reported(self):
        page = self.make_page(resistance="abc")
        CutoffFrequencyPage.run(page)
        self.assertEqual(self.rendered(page), "Resistance (ohm) must be a number")
        page._calculator.assert_not_called()
        self.assertIsNone(page.result)

    def test_non_positive_input_is_reported(self):
        for value, message in (
            ("0", "Capacitance (F) must be a finite value greater than 0"),
            ("-1", "Capacitance (F) must be a finite value greater than 0"),
            ("inf", "Capacitance (F) must be a finite value greater than 0"),
            ("nan", "Capacitance (F) must be a finite value greater than 0"),
        ):
            with self.subTest(value=value):
                page = self.make_page(capacitance=value)
                CutoffFrequencyPage.run(page)
                self.assertEqual(self.rendered(page), message)
                page._calculator.assert_not_called()

    def test_engine_failure_is_reported(self):
        page = self.make_page()
        page._calculator = Mock(side_effect=RuntimeError("engine not built"))
        CutoffFrequencyPage.run(page)
        self.assertEqual(self.rendered(page), "engine not built")
        self.assertIsNone(page.result)

    def test_unexpected_result_shape_is_reported(self):
        for value in (None, SimpleNamespace(cutoff_hz=1.0)):
            with self.subTest(value=value):
                page = self.make_page()
                page._calculator = Mock(return_value=value)
                CutoffFrequencyPage.run(page)
                self.assertTrue(self.rendered(page))
                self.assertIsNone(page.result)


if __name__ == "__main__":
    unittest.main()
