"""Parse Krillion results and label answer symbols for the plots."""

from dataclasses import dataclass
from datetime import datetime
import re
import unicodedata

import regex


PUZZLE = re.compile(r"(?:Krillion\s*#\s*|#\s*)?([0-9]+)(?:\s*🦐\ufe0f?)?", re.I)
SCORE = re.compile(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+")
GRAPHEME = regex.compile(r"\X")
EMOJI = regex.compile(r"\p{Extended_Pictographic}|\p{Regional_Indicator}|\u20e3")
PRESENTATION_SELECTORS = str.maketrans("", "", "\ufe0e\ufe0f")


RESULT_BY_UNICODE_NAME = {
    "BLACK LARGE SQUARE": "Miss",
    "BUBBLES": "Plankton",
    "CLOWN FACE": "Too Clever",
    "FISH": "Schooler",
    "SQUID": "Rare",
    "IZAKAYA LANTERN": "Deep Cut",
    "GLOWING STAR": "One in a Krillion",
}


@dataclass(frozen=True)
class Result:
    player: str
    puzzle: int
    score: int
    answers: str
    saved_at: datetime


def parse_fields(puzzle_text, score_text, answer_text):
    puzzle = PUZZLE.fullmatch(puzzle_text.strip())
    if not puzzle or len(puzzle[1]) > 15 or int(puzzle[1]) < 1:
        raise ValueError("Enter a positive puzzle number, such as 128 or Krillion #128.")
    score = score_text.strip()
    if not SCORE.fullmatch(score) or len(score.replace(",", "")) > 15:
        raise ValueError("Enter a nonnegative whole-number score, such as 275.")
    answers = "".join(answer_text.split())
    if len(answers) > 32767:
        raise ValueError("Enter no more than 32,767 answer characters.")
    if any(not EMOJI.search(symbol) for symbol in answer_symbols(answers)):
        raise ValueError("The answers field should contain only game symbols.")
    return int(puzzle[1]), int(score.replace(",", "")), answers


def parse_share(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) == 2:
        lines.append("")
    if len(lines) != 3:
        raise ValueError("Copy the puzzle number and score, plus the answer row if available.")
    return parse_fields(*lines)


def answer_symbols(answers):
    return GRAPHEME.findall(answers or "")


def answer_type(symbol):
    return symbol.translate(PRESENTATION_SELECTORS)


def answer_label(symbol):
    symbol = answer_type(symbol)
    if symbol == "🫧":  # Also works with older Python Unicode databases.
        return RESULT_BY_UNICODE_NAME["BUBBLES"]
    if symbol.endswith("\u20e3"):
        return f"Keycap {symbol[0]}"
    name = " + ".join(
        unicodedata.name(character, f"U+{ord(character):04X}")
        for character in symbol
        if character != "\u200d"
    )
    return RESULT_BY_UNICODE_NAME.get(name, name.title())
