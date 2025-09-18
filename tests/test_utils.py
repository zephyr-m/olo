"""Тесты утилит"""
import pytest
from utils.helpers import normalize_collection_name, calculate_cost, sanitize_log_input


class TestHelpers:
    def test_normalize_collection_name(self):
        assert normalize_collection_name("идеи") == "collection_"
        assert normalize_collection_name("test_name") == "test_name"
        assert normalize_collection_name("123invalid") == "collection_123invalid"
        assert normalize_collection_name("") == "collection_"

    def test_calculate_cost(self):
        result = calculate_cost(1000, 500, "gemini-2.5-flash")
        assert "input_cost" in result
        assert "output_cost" in result
        assert "total_cost" in result
        assert result["total_cost"] > 0

    def test_calculate_cost_unknown_model(self):
        result = calculate_cost(1000, 500, "unknown-model")
        assert result["total_cost"] == 0.0

    def test_sanitize_log_input(self):
        assert sanitize_log_input("test\nstring") == "test string"
        assert sanitize_log_input("a" * 200) == "a" * 100 + "..."
        assert sanitize_log_input("") == ""