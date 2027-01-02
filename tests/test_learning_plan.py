"""Tests for explicitly requested, sequential calculation rules."""

import unittest
from dataclasses import FrozenInstanceError
from fractions import Fraction

from math_sim.learning.assessment import AssessmentStatus
from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.plan import RuleRequest, execute_plan, validate_trace_replay
from math_sim.learning.trace import CalculationTrace, VerificationStatus


class LearningPlanTests(unittest.TestCase):
    """Check explicit rule dispatch and trace continuity."""

    def test_collect_constants_and_double_negation_compose_at_nested_paths(self):
        c = Expr.constant
        x = Expr.symbol("x")
        negated = Expr.multiply(c(-1), Expr.multiply(x, c(-1)))
        product = Expr.multiply(Expr.multiply(negated, c(2)), c(3))
        source = Expr.add(Expr.add(product, c(4)), c(5))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_double_negation", (0, 0, 0, 0)),
                RuleRequest("arithmetic.collect_multiplicative_constants", (0, 0)),
                RuleRequest("arithmetic.collect_additive_constants"),
            ),
        )
        expected_product = Expr.multiply(x, c(6))
        self.assertEqual(trace.steps[-1].output_expr, Expr.add(expected_product, c(9)))
        self.assertEqual(trace.steps[0].expression_path, (0, 0, 0, 0))
        self.assertEqual(trace.steps[1].expression_path, (0, 0))
        self.assertTrue(
            all(
                a.output_expr == b.input_expr
                for a, b in zip(trace.steps, trace.steps[1:])
            )
        )

    def test_collection_and_negation_reject_invalid_targets_and_paths(self):
        c = Expr.constant
        x = Expr.symbol("x")
        cases = (
            (
                "arithmetic.collect_additive_constants",
                Expr.add(Expr.add(x, c(2)), c(3)),
            ),
            (
                "arithmetic.collect_multiplicative_constants",
                Expr.multiply(Expr.multiply(x, c(2)), c(3)),
            ),
            (
                "arithmetic.remove_double_negation",
                Expr.multiply(c(-1), Expr.multiply(c(-1), x)),
            ),
        )
        for rule, source in cases:
            for path in ((0, 0, 0, 0), (-1,), (True,), (2,), [0]):
                with self.subTest(rule=rule, path=path), self.assertRaises(ValueError):
                    execute_plan(source, (RuleRequest(rule, path),))
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                execute_plan(x, (RuleRequest(rule),))

    def test_nested_power_then_constant_fold(self):
        c = Expr.constant
        source = Expr.add(Expr.power(c(4), c(Fraction(1, 2))), c(3))
        context = ExpressionContext("real", ("x is real",))
        requests = (
            RuleRequest("arithmetic.fold_exact_rational_power", (0,)),
            RuleRequest("arithmetic.add_constants"),
        )
        trace = execute_plan(source, requests, context)
        self.assertIsInstance(trace, CalculationTrace)
        self.assertIs(trace.context, context)
        self.assertIs(trace.steps[0].input_expr, source)
        self.assertEqual(trace.steps[0].output_expr, Expr.add(c(2), c(3)))
        self.assertEqual(trace.steps[1].input_expr, trace.steps[0].output_expr)
        self.assertEqual(trace.steps[1].output_expr, c(5))
        self.assertEqual(tuple(s.expression_path for s in trace.steps), ((0,), ()))
        self.assertTrue(
            all(s.verification is VerificationStatus.UNVERIFIED for s in trace.steps)
        )

    def test_integer_power_on_shared_subtree(self):
        c = Expr.constant
        shared = Expr.power(c(2), c(-3))
        source = Expr.multiply(shared, shared)
        trace = execute_plan(
            source,
            (RuleRequest("arithmetic.fold_integer_power", (1,)),),
        )
        self.assertIs(trace.steps[0].output_expr.args[0], shared)
        self.assertEqual(trace.steps[0].output_expr.args[1], c(Fraction(1, 8)))
        self.assertIsNone(trace.context)

    def test_zero_rules_follow_current_expression(self):
        c = Expr.constant
        source = Expr.add(Expr.add(c(0), c(4)), c(0))
        context = ExpressionContext("real", ())
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_added_zero", (0,)),
                RuleRequest("arithmetic.remove_added_zero"),
            ),
            context,
        )
        self.assertEqual(trace.steps[0].output_expr, Expr.add(c(4), c(0)))
        self.assertEqual(trace.steps[1].input_expr, trace.steps[0].output_expr)
        self.assertEqual(trace.steps[1].output_expr, c(4))
        self.assertIs(trace.context, context)
        self.assertTrue(
            all(s.verification is VerificationStatus.UNVERIFIED for s in trace.steps)
        )

    def test_subtracted_zero_plan(self):
        c = Expr.constant
        source = Expr.add(c(7), Expr.multiply(c(-1), c(0)))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.remove_subtracted_zero"),)
        )
        self.assertEqual(trace.steps[0].output_expr, c(7))
        with self.assertRaises(ValueError):
            execute_plan(source, (RuleRequest("arithmetic.remove_added_zero"),))
        with self.assertRaises(ValueError):
            execute_plan(
                source, (RuleRequest("arithmetic.remove_subtracted_zero", (1,)),)
            )

    def test_subtracted_self_plan_preserves_definedness(self):
        c = Expr.constant
        x = Expr.symbol("x")
        undefined = Expr.power(c(0), c(-1))
        for term in (x, undefined):
            for negative in (Expr.multiply(c(-1), term), Expr.multiply(term, c(-1))):
                with self.subTest(term=term, negative=negative):
                    source = Expr.multiply(Expr.add(term, negative), x)
                    trace = execute_plan(
                        source,
                        (RuleRequest("arithmetic.remove_subtracted_self", (0,)),),
                    )
                    step = trace.steps[0]
                    self.assertIs(step.input_expr, source)
                    self.assertEqual(step.output_expr, Expr.multiply(c(0), x))
                    self.assertIs(step.output_expr.args[1], x)
                    self.assertEqual(step.expression_path, (0,))
                    self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
                    self.assertEqual(step.conditions, ("減算対象の式が定義されている",))

    def test_subtracted_self_plan_rejects_invalid_targets_and_paths(self):
        c = Expr.constant
        x, y = Expr.symbol("x"), Expr.symbol("y")
        source = Expr.add(x, Expr.multiply(c(-1), y))
        for path in ((), (-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                execute_plan(
                    source, (RuleRequest("arithmetic.remove_subtracted_self", path),)
                )

    def test_distribution_plan_expands_and_replays(self):
        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.multiply(Expr.add(x, c(2)), c(3))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.distribute_multiplication"),
                RuleRequest("arithmetic.multiply_constants", (1,)),
            ),
        )
        self.assertEqual(
            trace.steps[0].output_expr,
            Expr.add(Expr.multiply(x, c(3)), Expr.multiply(c(2), c(3))),
        )
        self.assertEqual(
            trace.steps[1].output_expr, Expr.add(Expr.multiply(x, c(3)), c(6))
        )
        self.assertEqual(trace.steps[0].verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(trace.steps[0].expression_path, ())
        validate_trace_replay(trace)

    def test_distribution_plan_keeps_nested_branches_and_rejects_others(self):
        c = Expr.constant
        x, y = Expr.symbol("x"), Expr.symbol("y")
        source = Expr.add(Expr.multiply(c(2), Expr.add(x, y)), c(1))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.distribute_multiplication", (0,)),)
        )
        self.assertEqual(
            trace.steps[0].output_expr,
            Expr.add(Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(2), y)), c(1)),
        )
        both_sums = Expr.multiply(Expr.add(x, y), Expr.add(x, c(1)))
        for target, path in ((both_sums, ()), (Expr.multiply(x, y), ()), (c(2), ())):
            with self.subTest(target=target), self.assertRaises(ValueError):
                execute_plan(
                    target, (RuleRequest("arithmetic.distribute_multiplication", path),)
                )

    def test_available_rules_lists_the_supported_rules(self):
        from math_sim.learning.plan import available_rules

        rules = available_rules()
        self.assertIsInstance(rules, tuple)
        self.assertEqual(
            rules,
            (
                "arithmetic.fold_reciprocal",
                "arithmetic.extract_reciprocal_sign",
                "arithmetic.remove_double_reciprocal",
                "arithmetic.cancel_reciprocal_product",
                "arithmetic.collect_additive_constants",
                "arithmetic.collect_multiplicative_constants",
                "arithmetic.remove_double_negation",
                "arithmetic.remove_additive_identity",
                "arithmetic.remove_multiplicative_identity",
                "arithmetic.remove_added_zero",
                "arithmetic.remove_one_base_power",
                "arithmetic.remove_power_one",
                "arithmetic.remove_power_zero",
                "arithmetic.remove_multiplied_zero",
                "arithmetic.remove_zero_base_positive_integer_power",
                "arithmetic.remove_subtracted_self",
                "arithmetic.distribute_multiplication",
                "arithmetic.combine_like_terms",
                "arithmetic.factor_common_constant",
                "arithmetic.remove_subtracted_zero",
                "arithmetic.add_constants",
                "arithmetic.multiply_constants",
                "arithmetic.fold_integer_power",
                "arithmetic.fold_exact_rational_power",
            ),
        )

    def test_applicable_steps_lists_executable_hints(self):
        from math_sim.learning.plan import applicable_steps

        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(4), x))
        hints = applicable_steps(source)
        self.assertIn(RuleRequest("arithmetic.combine_like_terms"), hints)
        for hint in hints:
            with self.subTest(hint=hint):
                trace = execute_plan(source, (hint,))
                self.assertEqual(trace.steps[0].rule_id, hint.rule_id)
        with self.subTest("no hints for a symbol"):
            self.assertEqual(applicable_steps(x), ())
        with self.subTest("root first"):
            self.assertEqual(hints[0].path, ())

    def test_applicable_steps_are_ordered_from_the_root_left_to_right(self):
        from math_sim.learning.plan import applicable_steps

        c = Expr.constant
        source = Expr.add(
            Expr.multiply(c(2), c(3)),
            Expr.multiply(c(4), c(5)),
            Expr.multiply(c(6), c(7)),
        )
        paths = [hint.path for hint in applicable_steps(source)]
        self.assertEqual(paths, [(0,), (1,), (2,)])

    def test_every_hint_executes_on_representative_expressions(self):
        from math_sim.learning.plan import applicable_steps

        c = Expr.constant
        x = Expr.symbol("x")
        for source in (
            Expr.add(c(2), c(3)),
            Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(4), x)),
            Expr.multiply(c(2), Expr.add(x, c(3))),
            Expr.power(x, c(0)),
            Expr.multiply(x, Expr.power(x, c(-1))),
        ):
            for hint in applicable_steps(source):
                with self.subTest(source=source, hint=hint):
                    trace = execute_plan(source, (hint,))
                    self.assertEqual(trace.steps[0].rule_id, hint.rule_id)
                    self.assertEqual(trace.steps[0].expression_path, hint.path)

    def test_shortest_plan_reaches_the_target(self):
        from math_sim.learning.plan import shortest_plan

        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(4), x), c(6))
        target = Expr.add(Expr.multiply(c(6), x), c(6))
        plan = shortest_plan(source, target)
        self.assertIsNotNone(plan)
        trace = execute_plan(source, plan)
        self.assertEqual(trace.steps[-1].output_expr, target)
        self.assertEqual(shortest_plan(source, source), ())
        unreachable = Expr.multiply(c(2), x)
        self.assertIsNone(shortest_plan(source, unreachable, max_depth=1, max_states=2))

    def test_shortest_plan_keeps_boundary_limits_workable(self):
        from math_sim.learning.plan import shortest_plan

        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(c(2), c(3))
        target = c(5)
        # 開始式も展開数に含むため、上限 1 でも1手の解は見つかる
        self.assertEqual(
            shortest_plan(source, target, max_depth=1, max_states=1),
            (RuleRequest("arithmetic.add_constants"),),
        )
        self.assertIsNone(
            shortest_plan(source, Expr.multiply(c(2), x), max_depth=1, max_states=2)
        )

    def test_shortest_plan_validates_arguments(self):
        from math_sim.learning.plan import shortest_plan

        for value in ("x", 3, None):
            with self.subTest(value=value), self.assertRaises(TypeError):
                shortest_plan(value, Expr.constant(1))
        for kwargs in ({"max_depth": 0}, {"max_depth": True}, {"max_states": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                shortest_plan(Expr.constant(1), Expr.constant(2), **kwargs)

    def test_shortest_plan_finds_every_preset(self):
        from math_sim.application.learning_trace import LearningTraceCommand
        from math_sim.learning.plan import shortest_plan

        command = LearningTraceCommand()
        for exercise in command.exercise_names():
            with self.subTest(exercise=exercise):
                source, target = command.expected_expressions(exercise)
                plan = shortest_plan(source, target)
                self.assertIsNotNone(plan)
                result = command.execute(exercise, plan)
                self.assertNotEqual(
                    result.assessment.status, AssessmentStatus.INCOMPLETE
                )

    def test_applicable_steps_rejects_non_expressions(self):
        from math_sim.learning.plan import applicable_steps

        for value in ("x", 3, None):
            with self.subTest(value=value), self.assertRaises(TypeError):
                applicable_steps(value)

    def test_applicable_steps_is_bounded(self):
        from math_sim.learning.plan import applicable_steps

        source = Expr.add(
            *[Expr.multiply(Expr.constant(2), Expr.constant(3)) for _ in range(40)]
        )
        hints = applicable_steps(source)
        self.assertLessEqual(len(hints), 32)
        self.assertEqual(len(hints), len({(hint.rule_id, hint.path) for hint in hints}))

    def test_like_terms_plan_combines_after_expansion(self):
        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(
            Expr.multiply(c(2), Expr.add(x, c(3))), Expr.multiply(x, c(4))
        )
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.distribute_multiplication", (0,)),
                RuleRequest("arithmetic.combine_like_terms"),
                RuleRequest("arithmetic.multiply_constants", (1,)),
            ),
        )
        self.assertEqual(
            trace.steps[0].output_expr,
            Expr.add(
                Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(2), c(3))),
                Expr.multiply(x, c(4)),
            ),
        )
        self.assertEqual(
            trace.steps[1].output_expr,
            Expr.add(Expr.multiply(c(6), x), Expr.multiply(c(2), c(3))),
        )
        self.assertEqual(
            trace.steps[2].output_expr, Expr.add(Expr.multiply(c(6), x), c(6))
        )
        validate_trace_replay(trace)

    def test_power_one_and_one_base_plans(self):
        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(Expr.power(x, c(1)), Expr.power(c(1), x))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_power_one", (0,)),
                RuleRequest("arithmetic.remove_one_base_power", (1,)),
            ),
        )
        self.assertEqual(trace.steps[0].output_expr, Expr.add(x, Expr.power(c(1), x)))
        self.assertEqual(trace.steps[1].input_expr, trace.steps[0].output_expr)
        self.assertEqual(trace.steps[1].output_expr, Expr.add(x, c(1)))
        self.assertEqual(trace.steps[1].expression_path, (1,))
        self.assertEqual(trace.steps[1].verification, VerificationStatus.CONDITIONAL)
        self.assertTrue(trace.steps[1].conditions)

    def test_one_base_retains_undefined_exponent_condition(self):
        c = Expr.constant
        exponent = Expr.power(c(0), c(-1))
        trace = execute_plan(
            Expr.power(c(1), exponent),
            (RuleRequest("arithmetic.remove_one_base_power"),),
        )
        self.assertEqual(trace.steps[0].output_expr, c(1))
        self.assertEqual(trace.steps[0].verification, VerificationStatus.CONDITIONAL)
        self.assertTrue(trace.steps[0].conditions)

    def test_later_request_rejects_path_removed_by_prior_step(self):
        c = Expr.constant
        source = Expr.add(Expr.power(Expr.symbol("x"), c(1)), c(2))
        with self.assertRaises(ValueError):
            execute_plan(
                source,
                (
                    RuleRequest("arithmetic.remove_power_one", (0,)),
                    RuleRequest("arithmetic.remove_one_base_power", (0, 0)),
                ),
            )

    def test_power_one_plans_reject_wrong_targets(self):
        c = Expr.constant
        x = Expr.symbol("x")
        for invalid, rule in (
            (Expr.power(x, c(2)), "arithmetic.remove_power_one"),
            (Expr.power(x, c(1)), "arithmetic.remove_one_base_power"),
            (Expr.power(c(1), x), "arithmetic.remove_power_one"),
            (Expr.multiply(c(1), x), "arithmetic.remove_one_base_power"),
        ):
            with (
                self.subTest(invalid=invalid, rule=rule),
                self.assertRaises(ValueError),
            ):
                execute_plan(invalid, (RuleRequest(rule),))
        with self.assertRaises(ValueError):
            execute_plan(
                Expr.power(c(1), x),
                (RuleRequest("arithmetic.remove_one_base_power", (2,)),),
            )

    def test_reciprocal_plans_at_nested_paths(self):
        c = Expr.constant
        x = Expr.symbol("x")

        def reciprocal(value):
            return Expr.power(value, c(-1))

        cases = (
            ("fold_reciprocal", reciprocal(c(Fraction(-2, 3))), c(Fraction(-3, 2)), ()),
            (
                "extract_reciprocal_sign",
                reciprocal(Expr.multiply(c(-1), x)),
                Expr.multiply(c(-1), reciprocal(x)),
                ("逆数の対象因子が非ゼロ",),
            ),
            (
                "extract_reciprocal_sign",
                reciprocal(Expr.multiply(x, c(-1))),
                Expr.multiply(c(-1), reciprocal(x)),
                ("逆数の対象因子が非ゼロ",),
            ),
            (
                "remove_double_reciprocal",
                reciprocal(reciprocal(x)),
                x,
                ("逆数の対象因子が非ゼロ",),
            ),
            (
                "cancel_reciprocal_product",
                Expr.multiply(x, reciprocal(x)),
                c(1),
                ("共通因子が定義され、非ゼロである",),
            ),
            (
                "cancel_reciprocal_product",
                Expr.multiply(reciprocal(x), x),
                c(1),
                ("共通因子が定義され、非ゼロである",),
            ),
        )
        for rule, target, result, conditions in cases:
            with self.subTest(rule=rule, target=target):
                source = Expr.add(c(5), Expr.multiply(c(2), target))
                trace = execute_plan(
                    source, (RuleRequest("arithmetic." + rule, (1, 1)),)
                )
                step = trace.steps[0]
                self.assertIs(step.input_expr, source)
                self.assertEqual(
                    step.output_expr, Expr.add(c(5), Expr.multiply(c(2), result))
                )
                self.assertEqual(step.expression_path, (1, 1))
                self.assertEqual(step.conditions, conditions)
                self.assertEqual(
                    step.verification,
                    VerificationStatus.CONDITIONAL
                    if conditions
                    else VerificationStatus.UNVERIFIED,
                )

    def test_reciprocal_plan_uses_updated_expression(self):
        c = Expr.constant
        source = Expr.add(c(5), Expr.power(Expr.multiply(c(-1), c(4)), c(-1)))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.extract_reciprocal_sign", (1,)),
                RuleRequest("arithmetic.fold_reciprocal", (1, 1)),
            ),
        )
        self.assertEqual(trace.steps[1].input_expr, trace.steps[0].output_expr)
        self.assertEqual(
            trace.steps[1].output_expr,
            Expr.add(c(5), Expr.multiply(c(-1), c(Fraction(1, 4)))),
        )

    def test_reciprocal_plans_reject_invalid_targets(self):
        c = Expr.constant
        x, y = Expr.symbol("x"), Expr.symbol("y")

        def reciprocal(value):
            return Expr.power(value, c(-1))

        cases = (
            ("fold_reciprocal", reciprocal(c(0))),
            ("fold_reciprocal", reciprocal(x)),
            ("extract_reciprocal_sign", reciprocal(Expr.multiply(c(-1), c(0)))),
            ("extract_reciprocal_sign", reciprocal(Expr.multiply(x, y))),
            ("remove_double_reciprocal", reciprocal(reciprocal(c(0)))),
            ("remove_double_reciprocal", reciprocal(x)),
            ("cancel_reciprocal_product", Expr.multiply(c(0), reciprocal(c(0)))),
            ("cancel_reciprocal_product", Expr.multiply(x, reciprocal(y))),
        )
        for rule, target in cases:
            with self.subTest(rule=rule, target=target), self.assertRaises(ValueError):
                execute_plan(target, (RuleRequest("arithmetic." + rule),))
        for rule in (
            "fold_reciprocal",
            "extract_reciprocal_sign",
            "remove_double_reciprocal",
            "cancel_reciprocal_product",
        ):
            for path in ((-1,), (True,), [0], (9,)):
                with self.subTest(rule=rule, path=path), self.assertRaises(ValueError):
                    execute_plan(x, (RuleRequest("arithmetic." + rule, path),))

    def test_zero_power_and_product_plans_compose(self):
        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(
            Expr.multiply(Expr.power(x, c(0)), Expr.power(c(0), c(3))), c(4)
        )
        context = ExpressionContext("real", ())
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_power_zero", (0, 0)),
                RuleRequest(
                    "arithmetic.remove_zero_base_positive_integer_power", (0, 1)
                ),
                RuleRequest("arithmetic.remove_multiplied_zero", (0,)),
                RuleRequest("arithmetic.add_constants"),
            ),
            context,
        )
        self.assertIs(trace.context, context)
        self.assertIs(trace.steps[0].input_expr, source)
        self.assertEqual(
            tuple(step.expression_path for step in trace.steps),
            ((0, 0), (0, 1), (0,), ()),
        )
        self.assertEqual(
            tuple(step.output_expr for step in trace.steps),
            (
                Expr.add(Expr.multiply(c(1), Expr.power(c(0), c(3))), c(4)),
                Expr.add(Expr.multiply(c(1), c(0)), c(4)),
                Expr.add(c(0), c(4)),
                c(4),
            ),
        )
        self.assertTrue(
            all(
                a.output_expr == b.input_expr
                for a, b in zip(trace.steps, trace.steps[1:])
            )
        )
        self.assertEqual(
            tuple(step.verification for step in trace.steps),
            (
                VerificationStatus.CONDITIONAL,
                VerificationStatus.UNVERIFIED,
                VerificationStatus.CONDITIONAL,
                VerificationStatus.UNVERIFIED,
            ),
        )
        self.assertEqual(trace.steps[0].conditions, ("累乗の底が非ゼロ",))
        self.assertEqual(trace.steps[1].conditions, ())
        self.assertEqual(trace.steps[2].conditions, ("他の因子の式が定義されている",))

    def test_zero_rules_reject_invalid_targets_and_paths(self):
        c = Expr.constant
        x = Expr.symbol("x")
        cases = (
            ("remove_power_zero", Expr.power(c(0), c(0))),
            ("remove_power_zero", Expr.power(x, c(2))),
            ("remove_power_zero", Expr.power(x, x)),
            ("remove_multiplied_zero", Expr.multiply(c(0), c(0))),
            ("remove_multiplied_zero", Expr.multiply(x, c(1))),
            ("remove_zero_base_positive_integer_power", Expr.power(c(0), c(0))),
            ("remove_zero_base_positive_integer_power", Expr.power(c(0), c(-1))),
            (
                "remove_zero_base_positive_integer_power",
                Expr.power(c(0), c(Fraction(1, 2))),
            ),
            ("remove_zero_base_positive_integer_power", Expr.power(x, c(2))),
        )
        for rule, target in cases:
            with self.subTest(rule=rule, target=target), self.assertRaises(ValueError):
                execute_plan(target, (RuleRequest("arithmetic." + rule),))
        valid = (
            ("remove_power_zero", Expr.power(x, c(0))),
            ("remove_multiplied_zero", Expr.multiply(x, c(0))),
            ("remove_zero_base_positive_integer_power", Expr.power(c(0), c(2))),
        )
        for rule, target in valid:
            for path in ((-1,), (True,), [0], (2,), (0, 0)):
                with self.subTest(rule=rule, path=path), self.assertRaises(ValueError):
                    execute_plan(target, (RuleRequest("arithmetic." + rule, path),))

    def test_invalid_requests_and_rule_errors(self):
        source = Expr.power(Expr.constant(2), Expr.constant(Fraction(1, 2)))
        with self.assertRaises(ValueError):
            RuleRequest("unknown")
        for requests in (
            (),
            (RuleRequest("arithmetic.fold_integer_power"),),
            (RuleRequest("arithmetic.fold_exact_rational_power"),),
            (RuleRequest("arithmetic.fold_exact_rational_power", (9,)),),
        ):
            with self.subTest(requests=requests), self.assertRaises(ValueError):
                execute_plan(source, requests)
        with self.assertRaises(TypeError):
            execute_plan("x", (RuleRequest("arithmetic.add_constants"),))
        with self.assertRaises(TypeError):
            execute_plan(source, ("arithmetic.add_constants",))
        with self.assertRaises(TypeError):
            execute_plan(source, [RuleRequest("arithmetic.add_constants")])
        with self.assertRaises(TypeError):
            execute_plan(source, (RuleRequest("arithmetic.add_constants"),), "real")

    def test_requested_operation_must_match_target(self):
        source = Expr.multiply(Expr.constant(2), Expr.constant(3))
        with self.assertRaises(ValueError):
            execute_plan(source, (RuleRequest("arithmetic.add_constants"),))
        trace = execute_plan(source, (RuleRequest("arithmetic.multiply_constants"),))
        self.assertEqual(trace.steps[0].output_expr, Expr.constant(6))

    def test_request_limit_and_immutability(self):
        request = RuleRequest("arithmetic.add_constants")
        with self.assertRaises(FrozenInstanceError):
            request.rule_id = "other"
        with self.assertRaises(ValueError):
            execute_plan(Expr.constant(1), (request,) * 65)

    def test_sixty_four_steps_are_allowed(self):
        source = Expr.constant(1)
        for _ in range(64):
            source = Expr.add(source, Expr.constant(1))
        requests = tuple(
            RuleRequest("arithmetic.add_constants", (0,) * depth)
            for depth in reversed(range(64))
        )
        trace = execute_plan(source, requests)
        self.assertEqual(len(trace.steps), 64)
        self.assertEqual(trace.steps[-1].output_expr, Expr.constant(65))

    def test_invalid_paths(self):
        source = Expr.add(Expr.constant(1), Expr.constant(2))
        for path in ((-1,), (True,), [0], (5,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                execute_plan(source, (RuleRequest("arithmetic.add_constants", path),))
