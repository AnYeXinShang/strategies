"""Shared fixtures for strategy_parser tests."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from strategy_parser.parser import StrategyParser


# ---------------------------------------------------------------------------
# Sample markdown text used across multiple test modules
# ---------------------------------------------------------------------------

FULL_STRATEGY_MD = textwrap.dedent("""\
    > Name

    Test Strategy

    > Author

    TestAuthor

    > Strategy Description

    A simple test strategy for unit testing.

    > Strategy Arguments



    |Argument|Default|Description|
    |----|----|----|
    |period|14|Calculation period|
    |threshold|0.5|Signal threshold|

    > Source (javascript)

    ``` javascript
    function main() {
        var ticker = exchange.GetTicker();
        Log(ticker.Last);
    }
    ```

    > Detail

    https://www.fmz.com/strategy/123456

    > Last Modified

    2023-06-09 18:04:23
""")

MINIMAL_STRATEGY_MD = textwrap.dedent("""\
    > Name

    Minimal

    > Author

    MinAuthor

    > Source (python)

    ``` python
    def main():
        pass
    ```
""")

PYTHON_STRATEGY_MD = textwrap.dedent("""\
    > Name

    Python Bot

    > Author

    PyDev

    > Strategy Description

    Automated trading bot in Python.

    > Source (python)

    ``` python
    from web3 import Web3

    def transaction(addr, amount):
        bsc = "https://bsc-dataseed.binance.org/"
        web3 = Web3(Web3.HTTPProvider(bsc))
        return web3.eth.get_balance(addr)
    ```

    > Detail

    https://www.fmz.com/strategy/789012

    > Last Modified

    2024-01-15 10:30:00
""")

PINESCRIPT_STRATEGY_MD = textwrap.dedent("""\
    > Name

    Pine Indicator

    > Author

    PineAuthor

    > Source (PineScript)

    ``` pinescript
    //@version=5
    indicator("My Script")
    plot(close)
    ```
""")

NO_SOURCE_MD = textwrap.dedent("""\
    > Name

    Empty Strategy

    > Author

    Nobody
""")

BAD_URL_MD = textwrap.dedent("""\
    > Name

    Bad URL Strategy

    > Author

    Someone

    > Source (javascript)

    ``` javascript
    Log("hello")
    ```

    > Detail

    not-a-url
""")

DUPLICATE_ARGS_MD = textwrap.dedent("""\
    > Name

    Dup Args

    > Author

    Dev

    > Strategy Arguments



    |Argument|Default|Description|
    |----|----|----|
    |period|14|Period|
    |period|20|Duplicate period|

    > Source (javascript)

    ``` javascript
    Log("test")
    ```
""")


@pytest.fixture
def parser() -> StrategyParser:
    return StrategyParser()


@pytest.fixture
def tmp_strategy_dir(tmp_path: Path) -> Path:
    """Create a temporary directory with a few sample .md files."""
    (tmp_path / "full.md").write_text(FULL_STRATEGY_MD, encoding="utf-8")
    (tmp_path / "minimal.md").write_text(MINIMAL_STRATEGY_MD, encoding="utf-8")
    (tmp_path / "python.md").write_text(PYTHON_STRATEGY_MD, encoding="utf-8")
    # non-.md file should be ignored
    (tmp_path / "notes.txt").write_text("not a strategy", encoding="utf-8")
    return tmp_path
