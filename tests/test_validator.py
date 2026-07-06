"""Tests for strategy_parser.validator module."""

from __future__ import annotations

import textwrap

import pytest

from strategy_parser.parser import Strategy, StrategyArgument, StrategyParser
from strategy_parser.validator import (
    StrategyValidator,
    ValidationIssue,
    ValidationResult,
)

from .conftest import (
    BAD_URL_MD,
    DUPLICATE_ARGS_MD,
    FULL_STRATEGY_MD,
    MINIMAL_STRATEGY_MD,
    NO_SOURCE_MD,
    PYTHON_STRATEGY_MD,
)


@pytest.fixture
def validator() -> StrategyValidator:
    return StrategyValidator()


@pytest.fixture
def strict_validator() -> StrategyValidator:
    return StrategyValidator(
        require_detail_url=True,
        require_last_modified=True,
    )


@pytest.fixture
def parser() -> StrategyParser:
    return StrategyParser()


# ===================================================================
# ValidationResult dataclass
# ===================================================================


class TestValidationResult:
    def test_empty_is_valid(self) -> None:
        r = ValidationResult()
        assert r.is_valid is True
        assert r.errors == []
        assert r.warnings == []

    def test_with_error(self) -> None:
        r = ValidationResult(
            issues=[ValidationIssue(field_name="name", message="empty", severity="error")]
        )
        assert r.is_valid is False
        assert len(r.errors) == 1

    def test_with_warning_only(self) -> None:
        r = ValidationResult(
            issues=[
                ValidationIssue(
                    field_name="lang", message="odd language", severity="warning"
                )
            ]
        )
        assert r.is_valid is True
        assert len(r.warnings) == 1

    def test_mixed_issues(self) -> None:
        r = ValidationResult(
            issues=[
                ValidationIssue(field_name="a", message="err", severity="error"),
                ValidationIssue(field_name="b", message="warn", severity="warning"),
            ]
        )
        assert r.is_valid is False
        assert len(r.errors) == 1
        assert len(r.warnings) == 1


# ===================================================================
# Validate — full strategy (should be valid)
# ===================================================================


class TestValidateFullStrategy:
    def test_is_valid(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        result = validator.validate(s)
        assert result.is_valid is True

    def test_no_errors(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        result = validator.validate(s)
        assert result.errors == []

    def test_strategy_name_set(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        result = validator.validate(s)
        assert result.strategy_name == "Test Strategy"


# ===================================================================
# Validate — minimal strategy (valid with default config)
# ===================================================================


class TestValidateMinimalStrategy:
    def test_is_valid(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        result = validator.validate(s)
        assert result.is_valid is True


# ===================================================================
# Validate — no source (should fail with require_source=True)
# ===================================================================


class TestValidateNoSource:
    def test_missing_source_is_error(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(NO_SOURCE_MD)
        result = validator.validate(s)
        assert result.is_valid is False
        field_names = {i.field_name for i in result.errors}
        assert "source_code" in field_names
        assert "source_language" in field_names

    def test_no_source_allowed_when_not_required(
        self, parser: StrategyParser
    ) -> None:
        v = StrategyValidator(require_source=False)
        s = parser.parse_text(NO_SOURCE_MD)
        result = v.validate(s)
        assert result.is_valid is True


# ===================================================================
# Validate — empty strategy
# ===================================================================


class TestValidateEmptyStrategy:
    def test_all_required_fields_error(self, validator: StrategyValidator) -> None:
        s = Strategy()
        result = validator.validate(s)
        assert result.is_valid is False
        field_names = {i.field_name for i in result.errors}
        assert "name" in field_names
        assert "author" in field_names
        assert "source_code" in field_names

    def test_nothing_required(self) -> None:
        v = StrategyValidator(
            require_name=False,
            require_author=False,
            require_source=False,
        )
        s = Strategy()
        result = v.validate(s)
        assert result.is_valid is True


# ===================================================================
# Validate — bad URL
# ===================================================================


class TestValidateBadURL:
    def test_invalid_url_with_require(
        self, parser: StrategyParser
    ) -> None:
        v = StrategyValidator(require_detail_url=True)
        s = parser.parse_text(BAD_URL_MD)
        result = v.validate(s)
        assert result.is_valid is False
        assert any(i.field_name == "detail_url" for i in result.errors)

    def test_invalid_url_without_require(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(BAD_URL_MD)
        result = validator.validate(s)
        # URL is still invalid even if not required
        assert any(
            i.field_name == "detail_url" and i.severity == "error"
            for i in result.issues
        )


# ===================================================================
# Validate — duplicate arguments
# ===================================================================


class TestValidateDuplicateArgs:
    def test_duplicate_warning(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(DUPLICATE_ARGS_MD)
        result = validator.validate(s)
        dup_warnings = [
            i
            for i in result.warnings
            if "Duplicate" in i.message
        ]
        assert len(dup_warnings) == 1

    def test_still_valid_despite_warning(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(DUPLICATE_ARGS_MD)
        result = validator.validate(s)
        assert result.is_valid is True  # duplicates are warnings, not errors


# ===================================================================
# Validate — unsupported language
# ===================================================================


class TestValidateLanguage:
    def test_supported_languages_no_warning(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(PYTHON_STRATEGY_MD)
        result = validator.validate(s)
        lang_warnings = [i for i in result.warnings if i.field_name == "source_language"]
        assert lang_warnings == []

    def test_unsupported_language_warning(
        self, validator: StrategyValidator
    ) -> None:
        s = Strategy(
            name="X",
            author="Y",
            source_language="brainfuck",
            source_code="+++++",
        )
        result = validator.validate(s)
        assert any(
            i.field_name == "source_language" and i.severity == "warning"
            for i in result.issues
        )

    def test_custom_allowed_languages(self) -> None:
        v = StrategyValidator(allowed_languages=frozenset({"rust", "go"}))
        s = Strategy(
            name="X", author="Y", source_language="javascript", source_code="x"
        )
        result = v.validate(s)
        assert any(
            i.field_name == "source_language" and "javascript" in i.message
            for i in result.issues
        )


# ===================================================================
# Validate — last_modified date format
# ===================================================================


class TestValidateDate:
    def test_valid_date(self, parser: StrategyParser) -> None:
        v = StrategyValidator(require_last_modified=True)
        s = parser.parse_text(FULL_STRATEGY_MD)
        result = v.validate(s)
        date_issues = [i for i in result.issues if i.field_name == "last_modified"]
        assert date_issues == []

    def test_missing_date_error(self) -> None:
        v = StrategyValidator(require_last_modified=True)
        s = Strategy(name="X", author="Y", source_code="x", source_language="python")
        result = v.validate(s)
        assert any(
            i.field_name == "last_modified" and i.severity == "error"
            for i in result.issues
        )

    def test_bad_date_format_warning(self) -> None:
        v = StrategyValidator()
        s = Strategy(
            name="X",
            author="Y",
            source_code="x",
            source_language="python",
            last_modified="not-a-date",
        )
        result = v.validate(s)
        assert any(
            i.field_name == "last_modified" and i.severity == "warning"
            for i in result.issues
        )


# ===================================================================
# Validate — strict mode (require_detail_url + require_last_modified)
# ===================================================================


class TestStrictValidation:
    def test_full_passes_strict(
        self, strict_validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        result = strict_validator.validate(s)
        assert result.is_valid is True

    def test_minimal_fails_strict(
        self, strict_validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        result = strict_validator.validate(s)
        assert result.is_valid is False
        field_names = {i.field_name for i in result.errors}
        assert "detail_url" in field_names
        assert "last_modified" in field_names


# ===================================================================
# Validate — argument with empty name
# ===================================================================


class TestValidateArgumentEmptyName:
    def test_empty_name_error(self, validator: StrategyValidator) -> None:
        s = Strategy(
            name="X",
            author="Y",
            source_code="x",
            source_language="python",
            arguments=[StrategyArgument(name="", default="1", description="d")],
        )
        result = validator.validate(s)
        assert any(
            "name" in i.field_name and i.severity == "error"
            for i in result.issues
        )


# ===================================================================
# validate_batch
# ===================================================================


class TestValidateBatch:
    def test_batch_returns_same_count(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        strategies = [
            parser.parse_text(FULL_STRATEGY_MD),
            parser.parse_text(MINIMAL_STRATEGY_MD),
            parser.parse_text(NO_SOURCE_MD),
        ]
        results = validator.validate_batch(strategies)
        assert len(results) == 3

    def test_batch_identifies_invalid(
        self, validator: StrategyValidator, parser: StrategyParser
    ) -> None:
        strategies = [
            parser.parse_text(FULL_STRATEGY_MD),
            parser.parse_text(NO_SOURCE_MD),
        ]
        results = validator.validate_batch(strategies)
        valid_count = sum(1 for r in results if r.is_valid)
        assert valid_count == 1

    def test_empty_batch(self, validator: StrategyValidator) -> None:
        results = validator.validate_batch([])
        assert results == []


# ===================================================================
# ValidationIssue dataclass
# ===================================================================


class TestValidationIssue:
    def test_default_severity(self) -> None:
        issue = ValidationIssue(field_name="f", message="m")
        assert issue.severity == "error"

    def test_custom_severity(self) -> None:
        issue = ValidationIssue(field_name="f", message="m", severity="warning")
        assert issue.severity == "warning"


# ===================================================================
# SUPPORTED_LANGUAGES class attribute
# ===================================================================


class TestSupportedLanguages:
    def test_contains_expected(self) -> None:
        langs = StrategyValidator.SUPPORTED_LANGUAGES
        assert "javascript" in langs
        assert "python" in langs
        assert "pinescript" in langs

    def test_is_frozenset(self) -> None:
        assert isinstance(StrategyValidator.SUPPORTED_LANGUAGES, frozenset)
