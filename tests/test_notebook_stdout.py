"""Regression tests for stdout capture in notebook cell execution."""

import unittest
from unittest.mock import patch

from lateralus_lang.notebook import Notebook, NotebookCell, NotebookExecutor, OutputType


class TestNotebookStdout(unittest.TestCase):
    def setUp(self):
        self.executor = NotebookExecutor()
        self.cell = Notebook().add_code("example")

    def execute(self, stdout="", result=None, error=None):
        # Isolate the output handling from the compiler and fallback backend.
        def run(source, stdout_capture):
            stdout_capture.write(stdout)
            if error is not None:
                raise error
            return result

        with patch.object(self.executor, "_run_lateralus", side_effect=run):
            self.executor.execute_cell(self.cell)
        return [output.output_type for output in self.cell.outputs]

    def test_failure_preserves_stdout_before_error(self):
        self.assertEqual(
            self.execute("first line\nsecond line\n", error=ValueError("failed")),
            [OutputType.STREAM, OutputType.ERROR, OutputType.TIMING],
        )
        stream, error, timing = self.cell.outputs
        self.assertEqual(stream.text, "first line\nsecond line\n")
        self.assertEqual(stream.metadata["stream"], "stdout")
        self.assertEqual(error.error_name, "ValueError")
        self.assertEqual(error.data["evalue"], "failed")
        self.assertIn("ValueError: failed", error.traceback[-1])
        self.assertGreaterEqual(timing.elapsed_ms, 0)
        restored = NotebookCell.from_dict(self.cell.to_dict())
        self.assertEqual(restored.outputs[0].text, stream.text)

    def test_failure_without_stdout(self):
        self.assertEqual(
            self.execute(error=RuntimeError("failed")),
            [OutputType.ERROR, OutputType.TIMING],
        )

    def test_success_with_stdout_and_result(self):
        self.assertEqual(
            self.execute("progress\n", result=42),
            [OutputType.STREAM, OutputType.EXECUTE_RESULT, OutputType.TIMING],
        )
        self.assertEqual(self.cell.outputs[0].text, "progress\n")
        self.assertEqual(self.cell.outputs[1].text, "42")
        self.assertEqual(self.cell.outputs[1].execution_count, 1)

    def test_reexecution_replaces_previous_outputs(self):
        self.execute("old output\n", error=ValueError("failed"))
        self.assertEqual(self.execute(), [OutputType.TIMING])
        self.assertEqual(self.cell.execution_count, 2)

    def test_result_formatting_failure_preserves_stdout_once(self):
        class Unprintable:
            def __str__(self):
                raise ValueError("cannot format result")

        self.assertEqual(
            self.execute("progress\n", result=Unprintable()),
            [OutputType.STREAM, OutputType.ERROR, OutputType.TIMING],
        )
        self.assertEqual(self.cell.outputs[0].text, "progress\n")
        self.assertEqual(self.cell.outputs[1].data["evalue"], "cannot format result")
