"""Validation rules for parsed :class:`Strategy` objects."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from strategy_parser.parser import Strategy

_URL_RE = re.compile(r"^https?://\S+$")
_DATE_LOOSE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass
class ValidationIssue:
    """A single validation problem."""

    field_name: str
    message: str
    severity: str = "error"  # "error" | "warning"


@dataclass
class ValidationResult:
    """Aggregated outcome of validating one :class:`Strategy`."""

    strategy_name: str = ""
    file_path: str = ""
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]


class StrategyValidator:
    """Configurable validator for :class:`Strategy` objects."""

    SUPPORTED_LANGUAGES = frozenset(
        {"javascript", "python", "pinescript", "mylanguage", "c", "cpp", "blockly"}
    )

    def __init__(
        self,
        *,
        require_name: bool = True,
        require_author: bool = True,
        require_source: bool = True,
        require_detail_url: bool = False,
        require_last_modified: bool = False,
        allowed_languages: Optional[frozenset[str]] = None,
    ):
        self.require_name = require_name
        self.require_author = require_author
        self.require_source = require_source
        self.require_detail_url = require_detail_url
        self.require_last_modified = require_last_modified
        self.allowed_languages = (
            allowed_languages
            if allowed_languages is not None
            else self.SUPPORTED_LANGUAGES
        )

    def validate(self, strategy: Strategy) -> ValidationResult:
        """Run all validation checks against *strategy*."""
        result = ValidationResult(
            strategy_name=strategy.name,
            file_path=strategy.file_path,
        )

        if self.require_name:
            self._check_required(result, "name", strategy.name)
        if self.require_author:
            self._check_required(result, "author", strategy.author)
        if self.require_source:
            self._check_required(result, "source_code", strategy.source_code)
            self._check_required(
                result, "source_language", strategy.source_language
            )
        if self.require_detail_url:
            self._check_required(result, "detail_url", strategy.detail_url)
        if self.require_last_modified:
            self._check_required(
                result, "last_modified", strategy.last_modified
            )

        if strategy.source_language and strategy.source_language not in self.allowed_languages:
            result.issues.append(
                ValidationIssue(
                    field_name="source_language",
                    message=(
                        f"Unsupported language '{strategy.source_language}'; "
                        f"expected one of {sorted(self.allowed_languages)}"
                    ),
                    severity="warning",
                )
            )

        if strategy.detail_url and not _URL_RE.match(strategy.detail_url):
            result.issues.append(
                ValidationIssue(
                    field_name="detail_url",
                    message=f"Invalid URL format: '{strategy.detail_url}'",
                    severity="error",
                )
            )

        if strategy.last_modified and not _DATE_LOOSE_RE.search(strategy.last_modified):
            result.issues.append(
                ValidationIssue(
                    field_name="last_modified",
                    message=(
                        f"Cannot find a date (YYYY-MM-DD) in: '{strategy.last_modified}'"
                    ),
                    severity="warning",
                )
            )

        if strategy.arguments:
            self._check_arguments(result, strategy)

        return result

    def validate_batch(
        self, strategies: list[Strategy]
    ) -> list[ValidationResult]:
        """Validate multiple strategies, returning results in order."""
        return [self.validate(s) for s in strategies]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _check_required(
        result: ValidationResult, field_name: str, value: str
    ) -> None:
        if not value:
            result.issues.append(
                ValidationIssue(
                    field_name=field_name,
                    message=f"Required field '{field_name}' is empty",
                    severity="error",
                )
            )

    @staticmethod
    def _check_arguments(
        result: ValidationResult, strategy: Strategy
    ) -> None:
        seen_names: set[str] = set()
        for idx, arg in enumerate(strategy.arguments):
            if not arg.name:
                result.issues.append(
                    ValidationIssue(
                        field_name=f"arguments[{idx}].name",
                        message="Argument name is empty",
                        severity="error",
                    )
                )
            if arg.name in seen_names:
                result.issues.append(
                    ValidationIssue(
                        field_name=f"arguments[{idx}].name",
                        message=f"Duplicate argument name: '{arg.name}'",
                        severity="warning",
                    )
                )
            seen_names.add(arg.name)
