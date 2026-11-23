"""Run with python app.py."""

from datetime import datetime, timezone
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from filelock import Timeout
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from openpyxl.utils.exceptions import InvalidFileException

from charts import VIEWS, draw
from result import Result, parse_fields, parse_share
from workbook import DuplicateResult, History


WORKBOOK_ERRORS = (OSError, Timeout, BadZipFile, InvalidFileException, KeyError, ParseError)


class KrillionTracker:
    def __init__(self, root, history):
        self.root = root
        self.history = history
        self.players = []
        self.results = []
        self.player = tk.StringVar(root)
        self.puzzle = tk.StringVar(root)
        self.score = tk.StringVar(root)
        self.answers = tk.StringVar(root)
        self.status = tk.StringVar(root)
        self.view = tk.StringVar(root, value=VIEWS[0])

        root.title("Krillion Tracker")
        root.geometry("820x640")
        root.minsize(620, 500)
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=14, pady=(14, 6))
        submission = ttk.Frame(tabs, padding=20)
        analysis = ttk.Frame(tabs, padding=12)
        tabs.add(submission, text="Submit result")
        tabs.add(analysis, text="Analysis")

        submission.columnconfigure(1, weight=1)
        ttk.Label(submission, text="Player").grid(row=0, column=0, sticky="w", pady=6)
        self.player_menu = ttk.Combobox(submission, textvariable=self.player, state="readonly")
        self.player_menu.grid(row=0, column=1, sticky="ew", padx=10)
        ttk.Button(submission, text="Add player", command=self.add_player).grid(row=0, column=2)
        for row, (label, value) in enumerate(
            (("Puzzle #", self.puzzle), ("Total score", self.score), ("Answers", self.answers)), 1
        ):
            ttk.Label(submission, text=label).grid(row=row, column=0, sticky="w", pady=6)
            field = ttk.Entry(submission, textvariable=value)
            field.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(10, 0))
            field.bind("<Return>", self.submit)

        ttk.Label(
            submission, text="Enter the fields or copy the three-line result from your group chat."
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 14))
        buttons = ttk.Frame(submission)
        buttons.grid(row=5, column=0, columnspan=3, sticky="ew")
        ttk.Button(buttons, text="Paste result", command=self.paste_result).pack(side="left")
        ttk.Button(buttons, text="Submit", command=self.submit).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.cancel).pack(side="right", padx=8)

        filters = ttk.Frame(analysis)
        filters.pack(fill="x", pady=(0, 8))
        ttk.Label(filters, text="Chart").pack(side="left")
        picker = ttk.Combobox(filters, textvariable=self.view, values=VIEWS, state="readonly",
                              width=20)
        picker.pack(side="left", padx=(6, 18))
        picker.bind("<<ComboboxSelected>>", self.update_chart)
        ttk.Label(filters, text="Player").pack(side="left")
        self.chart_players = ttk.Combobox(filters, state="readonly", width=18)
        self.chart_players.pack(side="left", padx=6)
        self.chart_players.bind("<<ComboboxSelected>>", self.update_chart)
        ttk.Button(filters, text="Refresh", command=self.refresh).pack(side="right")

        self.figure = Figure(figsize=(7, 4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=analysis)
        toolbar = NavigationToolbar2Tk(self.canvas, analysis, pack_toolbar=False)
        toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        ttk.Label(root, textvariable=self.status, wraplength=590).pack(
            anchor="w", padx=16, pady=(2, 10)
        )
        self.set_data([], [])
        self.refresh()

    def set_data(self, players, results):
        chosen_player = self.player.get()
        chart_index = self.chart_players.current()
        chart_player = self.players[chart_index - 1] if chart_index > 0 else None
        self.players = sorted(players, key=str.casefold)
        self.results = results

        self.player_menu.configure(values=self.players)
        if chosen_player not in self.players:
            self.player.set(self.players[0] if len(self.players) == 1 else "")
        # Prefix entries so a player named "All players" stays selectable.
        self.chart_players.configure(values=["All players"] + [f"Player: {p}" for p in self.players])
        self.chart_players.current(
            self.players.index(chart_player) + 1 if chart_player in self.players else 0
        )
        self.update_chart()

    def update_chart(self, _event=None):
        index = self.chart_players.current()
        player = self.players[index - 1] if index > 0 else None
        draw(self.figure, self.results, self.view.get(), player)
        self.canvas.toolbar.update()
        self.canvas.draw_idle()

    def workbook_error(self, error):
        if isinstance(error, PermissionError):
            message = "Close the Excel workbook if it is open, then try again."
        elif isinstance(error, Timeout):
            message = "The workbook is busy. Try again in a moment."
        else:
            message = f"Check the workbook path and file contents.\n\n{error}"
        messagebox.showerror("Workbook could not be updated", message, parent=self.root)

    def refresh(self):
        try:
            self.set_data(*self.history.read())
        except WORKBOOK_ERRORS as error:
            self.workbook_error(error)
            return
        self.status.set(f"Workbook location: {self.history.path}")

    def add_player(self):
        name = simpledialog.askstring("Add player", "Player name", parent=self.root)
        if name is None:
            return
        try:
            self.set_data(*self.history.add_player(name))
        except ValueError as error:
            messagebox.showerror("Invalid player", str(error), parent=self.root)
            return
        except WORKBOOK_ERRORS as error:
            self.workbook_error(error)
            return
        self.player.set(name.strip())
        self.status.set(f"Added {self.player.get()}.")

    def paste_result(self):
        try:
            text = self.root.clipboard_get()
            puzzle, score, answers = parse_share(text)
        except tk.TclError:
            messagebox.showerror("Clipboard", "Copy the result text first.", parent=self.root)
            return
        except ValueError as error:
            messagebox.showerror("Invalid result", str(error), parent=self.root)
            return
        self.puzzle.set(str(puzzle))
        self.score.set(str(score))
        self.answers.set(answers)
        self.status.set("Result pasted. Choose a player and submit.")

    def clear_fields(self):
        for field in (self.puzzle, self.score, self.answers):
            field.set("")

    def cancel(self):
        self.clear_fields()
        self.status.set("Entry cleared.")

    def submit(self, _event=None):
        try:
            player = self.player.get()
            if not player:
                raise ValueError("Choose a player or add one first.")
            puzzle, score, answers = parse_fields(
                self.puzzle.get(), self.score.get(), self.answers.get()
            )
            result = Result(
                player, puzzle, score, answers, datetime.now(timezone.utc).replace(tzinfo=None)
            )
            try:
                data = self.history.save_result(result)
            except DuplicateResult as error:
                if not messagebox.askyesno("Replace result?", str(error), parent=self.root):
                    return
                data = self.history.save_result(result, replace=True)
        except ValueError as error:
            messagebox.showerror("Invalid result", str(error), parent=self.root)
            return
        except WORKBOOK_ERRORS as error:
            self.workbook_error(error)
            return
        self.set_data(*data)
        self.clear_fields()
        self.status.set(f"Saved {player}'s result for puzzle #{puzzle} to {self.history.path.name}.")


def main():
    root = tk.Tk()
    path = Path(__file__).resolve().with_name("krillion_history.xlsx")
    KrillionTracker(root, History(path))
    root.mainloop()


if __name__ == "__main__":
    main()
