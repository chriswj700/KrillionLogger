"""Store the roster and results in Excel and regenerate the history sheets."""

from pathlib import Path
import os
import re
import tempfile

from filelock import FileLock
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from result import Result, answer_label, answer_symbols, answer_type


RESULT_HEADERS = ("Player", "Puzzle #", "Score", "Answers", "Saved at (UTC)")
INVALID_SHEET_CHARS = re.compile(r"[\[\]:*?/\\]")
INVALID_TEXT = re.compile(r"[\x00-\x1f\x7f\ud800-\udfff\ufffe\uffff]")


class InvalidWorkbook(Exception):
    pass


class DuplicateResult(ValueError):
    pass


def check_duplicate(results, player, puzzle):
    if any(row.player == player and row.puzzle == puzzle for row in results):
        raise DuplicateResult(f"{player} already has a result for puzzle #{puzzle}.")


class History:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = FileLock(str(self.path) + ".lock", timeout=3)

    def read(self):
        if not self.path.exists():
            return [], []
        workbook = load_workbook(self.path, read_only=True, data_only=True)
        try:
            results_sheet = workbook["All Results"]
            headers = next(results_sheet.iter_rows(max_row=1, max_col=5, values_only=True), ())
            if headers != RESULT_HEADERS:
                raise InvalidWorkbook("The All Results sheet does not have the Krillion Tracker headers.")
            players = [
                name for (name,) in workbook["Players"].iter_rows(
                    min_row=2, max_col=1, values_only=True
                ) if name is not None
            ]
            results = [
                Result(*row) for row in results_sheet.iter_rows(
                    min_row=2, max_col=5, values_only=True
                ) if any(value is not None for value in row)
            ]
            return players, results
        finally:
            workbook.close()

    def create(self):
        with self.lock:
            if self.path.exists():
                raise FileExistsError("That workbook already exists. Choose a new filename.")
            self.write([], [])

    def add_player(self, text):
        player = text.strip()
        if not player or len(player) > 60 or INVALID_TEXT.search(player):
            raise ValueError("Enter a player name of 1 to 60 characters on one line.")
        with self.lock:
            players, results = self.read()
            if any(name.casefold() == player.casefold() for name in players):
                raise ValueError("That player is already in the list.")
            players.append(player)
            self.write(players, results)
        return players, results

    def save_result(self, result):
        with self.lock:
            players, results = self.read()
            if result.player not in players:
                raise ValueError("Choose a player from the list.")
            check_duplicate(results, result.player, result.puzzle)
            results.append(result)
            self.write(players, results)
        return players, results

    def write(self, players, results):
        workbook = Workbook()
        workbook.remove(workbook.active)
        results = sorted(results, key=lambda row: (row.puzzle, row.player.casefold()))
        results_sheet = workbook.create_sheet("All Results")
        add_table(results_sheet, RESULT_HEADERS, map(result_row, results),
                  (24, 13, 13, 38, 24), date_column=5)
        players_sheet = workbook.create_sheet("Players")
        answer_sheet = workbook.create_sheet("Answers")
        add_table(
            answer_sheet, ("Player", "Puzzle #", "Position", "Symbol", "Answer type"),
            (
                (row.player, row.puzzle, position, symbol, answer_label(answer_type(symbol)))
                for row in results
                for position, symbol in enumerate(answer_symbols(row.answers), start=1)
            ),
            (24, 13, 12, 13, 42),
        )

        player_tabs = []
        for player in players:
            title = "Player - " + INVALID_SHEET_CHARS.sub("_", player)
            title = title[:31].rstrip("' ")
            suffix = 2
            candidate = title
            while candidate.casefold() in {name.casefold() for name in workbook.sheetnames}:
                ending = f" ({suffix})"
                candidate = title[:31 - len(ending)] + ending
                suffix += 1
            sheet = workbook.create_sheet(candidate)
            add_table(
                sheet, RESULT_HEADERS[1:],
                (result_row(row)[1:] for row in results if row.player == player),
                (13, 13, 38, 24), date_column=4,
            )
            player_tabs.append((player, sheet.title))

        add_table(players_sheet, ("Player", "History worksheet"), player_tabs, (24, 36))

        # Save beside the workbook so replacement is atomic on the same filesystem.
        descriptor, temp_name = tempfile.mkstemp(suffix=".xlsx", dir=self.path.parent)
        os.close(descriptor)
        try:
            workbook.save(temp_name)
            os.replace(temp_name, self.path)
        finally:
            Path(temp_name).unlink(missing_ok=True)
            workbook.close()


def result_row(result):
    return result.player, result.puzzle, result.score, result.answers, result.saved_at


def add_table(sheet, headers, rows, widths, date_column=None):
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="23556A")
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 23
    for row_index, row in enumerate(rows, start=2):
        sheet.append(row)
        for cell in sheet[row_index]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
        if date_column is not None:
            sheet.cell(row_index, date_column).number_format = "yyyy-mm-dd hh:mm:ss"
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
