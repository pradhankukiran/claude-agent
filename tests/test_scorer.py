"""Tests for GAIA answer scorer."""

import pytest

from eval.scorer import normalize_number_str, normalize_str, question_scorer


class TestNormalizeNumber:
    def test_plain(self):
        assert normalize_number_str("42") == 42.0

    def test_currency(self):
        assert normalize_number_str("$1,234.56") == 1234.56

    def test_percent(self):
        assert normalize_number_str("95%") == 95.0

    def test_invalid(self):
        assert normalize_number_str("not a number") == float("inf")


class TestNormalizeStr:
    def test_basic(self):
        assert normalize_str("Hello, World!") == "helloworld"

    def test_keep_punct(self):
        assert normalize_str("Hello, World!", remove_punct=False) == "hello,world!"

    def test_whitespace(self):
        assert normalize_str("  multiple   spaces  ") == "multiplespaces"


class TestQuestionScorer:
    def test_exact_string(self):
        assert question_scorer("Paris", "Paris") is True

    def test_case_insensitive(self):
        assert question_scorer("paris", "Paris") is True

    def test_numeric(self):
        assert question_scorer("42", "42") is True

    def test_numeric_with_formatting(self):
        assert question_scorer("1234", "$1,234") is True

    def test_numeric_mismatch(self):
        assert question_scorer("43", "42") is False

    def test_list(self):
        assert question_scorer("apple, banana, cherry", "apple, banana, cherry") is True

    def test_list_wrong_order(self):
        # GAIA uses ordered comparison
        assert question_scorer("banana, apple, cherry", "apple, banana, cherry") is False

    def test_list_length_mismatch(self):
        assert question_scorer("apple, banana", "apple, banana, cherry") is False

    def test_mixed_list(self):
        assert question_scorer("Paris, 42, London", "Paris, 42, London") is True

    def test_empty_model(self):
        assert question_scorer("", "Paris") is False

    def test_none_model(self):
        assert question_scorer(None, "Paris") is False

    def test_string_with_punctuation(self):
        assert question_scorer("Hello World!", "hello world") is True

    def test_whitespace_differences(self):
        assert question_scorer("  Paris  ", "Paris") is True
