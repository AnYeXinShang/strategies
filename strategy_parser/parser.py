"""Parser for FMZ strategy markdown files.

Each markdown file in this repository follows a structured format with sections
delimited by ``> SectionName`` headers. This module extracts metadata, source
code, and other fields into a typed dataclass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class StrategyArgument:
    """A single configurable argument for a strategy."""

    name: str
    default: str
    description: str


@dataclass
class Strategy:
    """Parsed representation of one strategy markdown file."""

    name: str = ""
    author: str = ""
    description: str = ""
    arguments: list[StrategyArgument] = field(default_factory=list)
    source_language: str = ""
    source_code: str = ""
    detail_url: str = ""
    last_modified: str = ""
    file_path: str = ""


_SECTION_RE = re.compile(r"^>\s+(.+)$", re.MULTILINE)
_SOURCE_HEADER_RE = re.compile(r"^Source\s*\((\w+)\)$", re.IGNORECASE)
_TABLE_ROW_RE = re.compile(r"^\|(.+)\|$")
_TABLE_SEP_RE = re.compile(r"^\|[-|]+\|$")


class StrategyParser:
    """Stateless parser that converts markdown text into :class:`Strategy`."""

    def parse_file(self, path: str | Path) -> Strategy:
        """Read and parse a single markdown file."""
        path = Path(path)
        text = path.read_text(encoding="utf-8")
        strategy = self.parse_text(text)
        strategy.file_path = str(path)
        return strategy

    def parse_text(self, text: str) -> Strategy:
        """Parse raw markdown text into a :class:`Strategy`."""
        sections = self._split_sections(text)
        strategy = Strategy()

        strategy.name = sections.get("Name", "").strip()
        strategy.author = sections.get("Author", "").strip()
        strategy.description = sections.get("Strategy Description", "").strip()
        strategy.detail_url = sections.get("Detail", "").strip()
        strategy.last_modified = sections.get("Last Modified", "").strip()

        source_key = self._find_source_key(sections)
        if source_key is not None:
            match = _SOURCE_HEADER_RE.match(source_key)
            if match:
                strategy.source_language = match.group(1).lower()
            strategy.source_code = self._extract_code_block(
                sections[source_key]
            )

        args_text = sections.get("Strategy Arguments", "")
        if args_text.strip():
            strategy.arguments = self._parse_arguments(args_text)

        return strategy

    def parse_directory(self, directory: str | Path) -> list[Strategy]:
        """Parse all ``.md`` files in *directory* (non-recursive)."""
        directory = Path(directory)
        strategies: list[Strategy] = []
        for md_file in sorted(directory.glob("*.md")):
            strategies.append(self.parse_file(md_file))
        return strategies

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _split_sections(text: str) -> dict[str, str]:
        """Split markdown into ``{section_name: body}`` pairs."""
        sections: dict[str, str] = {}
        matches = list(_SECTION_RE.finditer(text))
        for i, m in enumerate(matches):
            key = m.group(1).strip()
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            sections[key] = text[start:end]
        return sections

    @staticmethod
    def _find_source_key(sections: dict[str, str]) -> Optional[str]:
        """Return the section key that looks like ``Source (lang)``."""
        for key in sections:
            if _SOURCE_HEADER_RE.match(key):
                return key
        return None

    @staticmethod
    def _extract_code_block(text: str) -> str:
        """Return the content of the first fenced code block in *text*."""
        pattern = re.compile(r"```\s*\w*\n(.*?)```", re.DOTALL)
        m = pattern.search(text)
        if m:
            return m.group(1).strip()
        return text.strip()

    @staticmethod
    def _parse_arguments(text: str) -> list[StrategyArgument]:
        """Parse a markdown table of strategy arguments."""
        args: list[StrategyArgument] = []
        lines = text.strip().splitlines()
        data_lines = [
            line
            for line in lines
            if _TABLE_ROW_RE.match(line.strip())
            and not _TABLE_SEP_RE.match(line.strip())
        ]
        # Skip the header row (first data line is typically the header)
        for line in data_lines[1:]:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3:
                args.append(
                    StrategyArgument(
                        name=cells[0],
                        default=cells[1],
                        description=cells[2],
                    )
                )
        return args
