"""Tests for strategy_parser.parser module."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from strategy_parser.parser import Strategy, StrategyArgument, StrategyParser

from .conftest import (
    BAD_URL_MD,
    DUPLICATE_ARGS_MD,
    FULL_STRATEGY_MD,
    MINIMAL_STRATEGY_MD,
    NO_SOURCE_MD,
    PINESCRIPT_STRATEGY_MD,
    PYTHON_STRATEGY_MD,
)


# ===================================================================
# parse_text — full strategy
# ===================================================================


class TestParseFullStrategy:
    def test_name(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert s.name == "Test Strategy"

    def test_author(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert s.author == "TestAuthor"

    def test_description(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert "simple test strategy" in s.description

    def test_source_language(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert s.source_language == "javascript"

    def test_source_code_extracted(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert "exchange.GetTicker()" in s.source_code
        assert "```" not in s.source_code

    def test_detail_url(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert s.detail_url == "https://www.fmz.com/strategy/123456"

    def test_last_modified(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert s.last_modified == "2023-06-09 18:04:23"

    def test_arguments_count(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        assert len(s.arguments) == 2

    def test_argument_fields(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        arg = s.arguments[0]
        assert arg.name == "period"
        assert arg.default == "14"
        assert arg.description == "Calculation period"

    def test_second_argument(self, parser: StrategyParser) -> None:
        s = parser.parse_text(FULL_STRATEGY_MD)
        arg = s.arguments[1]
        assert arg.name == "threshold"
        assert arg.default == "0.5"


# ===================================================================
# parse_text — minimal strategy (missing optional fields)
# ===================================================================


class TestParseMinimalStrategy:
    def test_name(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.name == "Minimal"

    def test_author(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.author == "MinAuthor"

    def test_description_empty(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.description == ""

    def test_no_arguments(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.arguments == []

    def test_detail_url_empty(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.detail_url == ""

    def test_last_modified_empty(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.last_modified == ""

    def test_source_language(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert s.source_language == "python"

    def test_source_code(self, parser: StrategyParser) -> None:
        s = parser.parse_text(MINIMAL_STRATEGY_MD)
        assert "def main():" in s.source_code


# ===================================================================
# parse_text — Python strategy
# ===================================================================


class TestParsePythonStrategy:
    def test_language(self, parser: StrategyParser) -> None:
        s = parser.parse_text(PYTHON_STRATEGY_MD)
        assert s.source_language == "python"

    def test_code_content(self, parser: StrategyParser) -> None:
        s = parser.parse_text(PYTHON_STRATEGY_MD)
        assert "from web3 import Web3" in s.source_code
        assert "def transaction" in s.source_code

    def test_url(self, parser: StrategyParser) -> None:
        s = parser.parse_text(PYTHON_STRATEGY_MD)
        assert s.detail_url == "https://www.fmz.com/strategy/789012"


# ===================================================================
# parse_text — PineScript strategy (case-insensitive header)
# ===================================================================


class TestParsePineScript:
    def test_language_lowercase(self, parser: StrategyParser) -> None:
        s = parser.parse_text(PINESCRIPT_STRATEGY_MD)
        assert s.source_language == "pinescript"

    def test_code(self, parser: StrategyParser) -> None:
        s = parser.parse_text(PINESCRIPT_STRATEGY_MD)
        assert "plot(close)" in s.source_code


# ===================================================================
# parse_text — no source
# ===================================================================


class TestParseNoSource:
    def test_source_language_empty(self, parser: StrategyParser) -> None:
        s = parser.parse_text(NO_SOURCE_MD)
        assert s.source_language == ""

    def test_source_code_empty(self, parser: StrategyParser) -> None:
        s = parser.parse_text(NO_SOURCE_MD)
        assert s.source_code == ""


# ===================================================================
# parse_text — duplicate arguments
# ===================================================================


class TestDuplicateArguments:
    def test_both_parsed(self, parser: StrategyParser) -> None:
        s = parser.parse_text(DUPLICATE_ARGS_MD)
        assert len(s.arguments) == 2
        assert s.arguments[0].name == "period"
        assert s.arguments[1].name == "period"


# ===================================================================
# parse_text — empty / whitespace input
# ===================================================================


class TestEdgeCases:
    def test_empty_string(self, parser: StrategyParser) -> None:
        s = parser.parse_text("")
        assert s.name == ""
        assert s.source_code == ""

    def test_whitespace_only(self, parser: StrategyParser) -> None:
        s = parser.parse_text("   \n\n  ")
        assert s.name == ""

    def test_no_sections(self, parser: StrategyParser) -> None:
        s = parser.parse_text("Just some random text without any sections.")
        assert s.name == ""
        assert s.author == ""

    def test_code_block_without_language_tag(self, parser: StrategyParser) -> None:
        md = textwrap.dedent("""\
            > Name

            Bare Code

            > Source (javascript)

            ```
            console.log("hi")
            ```
        """)
        s = parser.parse_text(md)
        assert 'console.log("hi")' in s.source_code

    def test_multiple_code_blocks_takes_first(self, parser: StrategyParser) -> None:
        md = textwrap.dedent("""\
            > Name

            Multi

            > Source (python)

            ``` python
            first_block = True
            ```

            ``` python
            second_block = True
            ```
        """)
        s = parser.parse_text(md)
        assert "first_block" in s.source_code
        assert "second_block" not in s.source_code


# ===================================================================
# parse_text — arguments table edge cases
# ===================================================================


class TestArgumentsParsing:
    def test_empty_arguments_section(self, parser: StrategyParser) -> None:
        md = textwrap.dedent("""\
            > Name

            NoArgs

            > Strategy Arguments

            > Source (javascript)

            ``` javascript
            Log("test")
            ```
        """)
        s = parser.parse_text(md)
        assert s.arguments == []

    def test_table_header_only(self, parser: StrategyParser) -> None:
        md = textwrap.dedent("""\
            > Name

            HeaderOnly

            > Strategy Arguments

            |Argument|Default|Description|
            |----|----|----|

            > Source (javascript)

            ``` javascript
            Log("test")
            ```
        """)
        s = parser.parse_text(md)
        assert s.arguments == []

    def test_argument_with_extra_columns(self, parser: StrategyParser) -> None:
        md = textwrap.dedent("""\
            > Name

            Extra

            > Strategy Arguments

            |Argument|Default|Description|Extra|
            |----|----|----|------|
            |foo|bar|desc|extra_val|

            > Source (javascript)

            ``` javascript
            Log("test")
            ```
        """)
        s = parser.parse_text(md)
        assert len(s.arguments) == 1
        assert s.arguments[0].name == "foo"


# ===================================================================
# parse_file
# ===================================================================


class TestParseFile:
    def test_parse_file_sets_path(self, parser: StrategyParser, tmp_path: Path) -> None:
        f = tmp_path / "sample.md"
        f.write_text(FULL_STRATEGY_MD, encoding="utf-8")
        s = parser.parse_file(f)
        assert s.file_path == str(f)
        assert s.name == "Test Strategy"

    def test_parse_file_with_str_path(self, parser: StrategyParser, tmp_path: Path) -> None:
        f = tmp_path / "str_path.md"
        f.write_text(MINIMAL_STRATEGY_MD, encoding="utf-8")
        s = parser.parse_file(str(f))
        assert s.name == "Minimal"


# ===================================================================
# parse_directory
# ===================================================================


class TestParseDirectory:
    def test_parses_only_md_files(
        self, parser: StrategyParser, tmp_strategy_dir: Path
    ) -> None:
        results = parser.parse_directory(tmp_strategy_dir)
        assert len(results) == 3  # full.md, minimal.md, python.md

    def test_sorted_by_filename(
        self, parser: StrategyParser, tmp_strategy_dir: Path
    ) -> None:
        results = parser.parse_directory(tmp_strategy_dir)
        names = [s.name for s in results]
        assert names == ["Test Strategy", "Minimal", "Python Bot"]

    def test_each_has_file_path(
        self, parser: StrategyParser, tmp_strategy_dir: Path
    ) -> None:
        results = parser.parse_directory(tmp_strategy_dir)
        for s in results:
            assert s.file_path.endswith(".md")

    def test_empty_directory(self, parser: StrategyParser, tmp_path: Path) -> None:
        results = parser.parse_directory(tmp_path)
        assert results == []


# ===================================================================
# _split_sections internals
# ===================================================================


class TestSplitSections:
    def test_basic_split(self) -> None:
        text = "> Name\n\nHello\n\n> Author\n\nWorld"
        sections = StrategyParser._split_sections(text)
        assert "Name" in sections
        assert "Author" in sections
        assert "Hello" in sections["Name"]
        assert "World" in sections["Author"]

    def test_empty_text(self) -> None:
        sections = StrategyParser._split_sections("")
        assert sections == {}

    def test_single_section(self) -> None:
        sections = StrategyParser._split_sections("> Only\n\ncontent")
        assert len(sections) == 1
        assert "content" in sections["Only"]


# ===================================================================
# _extract_code_block internals
# ===================================================================


class TestExtractCodeBlock:
    def test_fenced_block(self) -> None:
        text = "``` python\nprint('hi')\n```"
        assert StrategyParser._extract_code_block(text) == "print('hi')"

    def test_no_fence(self) -> None:
        text = "raw code here"
        assert StrategyParser._extract_code_block(text) == "raw code here"

    def test_empty_block(self) -> None:
        text = "```\n```"
        assert StrategyParser._extract_code_block(text) == ""

    def test_multiline_code(self) -> None:
        text = "``` js\nline1\nline2\nline3\n```"
        result = StrategyParser._extract_code_block(text)
        assert "line1" in result
        assert "line3" in result


# ===================================================================
# Strategy dataclass defaults
# ===================================================================


class TestStrategyDefaults:
    def test_default_values(self) -> None:
        s = Strategy()
        assert s.name == ""
        assert s.author == ""
        assert s.description == ""
        assert s.arguments == []
        assert s.source_language == ""
        assert s.source_code == ""
        assert s.detail_url == ""
        assert s.last_modified == ""
        assert s.file_path == ""


# ===================================================================
# StrategyArgument dataclass
# ===================================================================


class TestStrategyArgument:
    def test_fields(self) -> None:
        arg = StrategyArgument(name="n", default="d", description="desc")
        assert arg.name == "n"
        assert arg.default == "d"
        assert arg.description == "desc"


# ===================================================================
# Integration: parse a real-world-like file
# ===================================================================


class TestRealWorldLike:
    """Parse markdown that resembles an actual file from the repo."""

    REAL_MD = textwrap.dedent("""\
        > Name

        马丁格尔测试

        > Author

        Zer3192



        > Source (javascript)

        ``` javascript
        var baseAmount = 0.001;
        var martingaleFactor = 1.01;

        function main() {
            while (true) {
                var ticker = exchange.GetTicker();
                var price = ticker.Last;
                Sleep(1000);
            }
        }
        ```

        > Detail

        https://www.fmz.com/strategy/416879

        > Last Modified

        2023-06-09 18:04:23
    """)

    def test_chinese_name(self, parser: StrategyParser) -> None:
        s = parser.parse_text(self.REAL_MD)
        assert s.name == "马丁格尔测试"

    def test_author(self, parser: StrategyParser) -> None:
        s = parser.parse_text(self.REAL_MD)
        assert s.author == "Zer3192"

    def test_javascript(self, parser: StrategyParser) -> None:
        s = parser.parse_text(self.REAL_MD)
        assert s.source_language == "javascript"
        assert "exchange.GetTicker()" in s.source_code

    def test_detail_url(self, parser: StrategyParser) -> None:
        s = parser.parse_text(self.REAL_MD)
        assert "416879" in s.detail_url

    def test_date(self, parser: StrategyParser) -> None:
        s = parser.parse_text(self.REAL_MD)
        assert "2023-06-09" in s.last_modified
