"""
Тесты валидаторов
"""
import pytest
from utils.validators import (
    validate_text_input, validate_collection_name, 
    validate_page_params, sanitize_log_input
)
from utils.exceptions import ValidationException


class TestTextValidation:
    """Тесты валидации текста"""
    
    def test_valid_text(self):
        """Тест валидного текста"""
        result = validate_text_input("Hello world")
        assert result == "Hello world"
    
    def test_empty_text(self):
        """Тест пустого текста"""
        with pytest.raises(ValidationException, match="Text cannot be empty"):
            validate_text_input("")
    
    def test_whitespace_text(self):
        """Тест текста из пробелов"""
        with pytest.raises(ValidationException, match="Text cannot be empty"):
            validate_text_input("   ")
    
    def test_text_too_long(self):
        """Тест слишком длинного текста"""
        long_text = "a" * 10001
        with pytest.raises(ValidationException, match="must not exceed"):
            validate_text_input(long_text)
    
    def test_text_trimming(self):
        """Тест обрезки пробелов"""
        result = validate_text_input("  hello  ")
        assert result == "hello"


class TestCollectionNameValidation:
    """Тесты валидации имени коллекции"""
    
    def test_valid_name(self):
        """Тест валидного имени"""
        result = validate_collection_name("my_collection")
        assert result == "my_collection"
    
    def test_name_with_numbers(self):
        """Тест имени с цифрами"""
        result = validate_collection_name("collection123")
        assert result == "collection123"
    
    def test_invalid_start(self):
        """Тест имени, начинающегося с цифры"""
        with pytest.raises(ValidationException, match="must start with letter"):
            validate_collection_name("123collection")
    
    def test_invalid_characters(self):
        """Тест имени с недопустимыми символами"""
        with pytest.raises(ValidationException, match="must start with letter"):
            validate_collection_name("my-collection")
    
    def test_too_long_name(self):
        """Тест слишком длинного имени"""
        long_name = "a" * 65
        with pytest.raises(ValidationException, match="must not exceed 64"):
            validate_collection_name(long_name)


class TestPageValidation:
    """Тесты валидации пагинации"""
    
    def test_valid_params(self):
        """Тест валидных параметров"""
        page, size = validate_page_params(1, 20)
        assert page == 1
        assert size == 20
    
    def test_invalid_page(self):
        """Тест невалидной страницы"""
        with pytest.raises(ValidationException, match="Page must be >= 1"):
            validate_page_params(0, 20)
    
    def test_invalid_size(self):
        """Тест невалидного размера"""
        with pytest.raises(ValidationException, match="Size must be >= 1"):
            validate_page_params(1, 0)
    
    def test_size_too_large(self):
        """Тест слишком большого размера"""
        with pytest.raises(ValidationException, match="must not exceed"):
            validate_page_params(1, 101)


class TestLogSanitization:
    """Тесты санитизации логов"""
    
    def test_normal_text(self):
        """Тест обычного текста"""
        result = sanitize_log_input("Hello world")
        assert result == "Hello world"
    
    def test_newlines_removed(self):
        """Тест удаления переносов строк"""
        result = sanitize_log_input("Hello\nworld\r\ntest")
        assert result == "Hello world test"
    
    def test_length_limit(self):
        """Тест ограничения длины"""
        long_text = "a" * 600
        result = sanitize_log_input(long_text)
        assert len(result) == 500
    
    def test_empty_input(self):
        """Тест пустого ввода"""
        result = sanitize_log_input("")
        assert result == ""