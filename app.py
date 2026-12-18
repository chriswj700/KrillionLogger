"""Run with python app.py."""

from datetime import datetime, timezone
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from filelock import Timeout
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from openpyxl.utils.exceptions import InvalidFileException

from charts import PLAYER_PALETTE, VIEWS, draw
from result import Result, parse_fields, parse_share
from superlatives import award_rows
from workbook import DuplicateResult, History, InvalidWorkbook


WORKBOOK_ERRORS = (OSError, Timeout, BadZipFile, InvalidFileException, KeyError, ParseError, InvalidWorkbook)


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

        root.title(f"Krillion Tracker — {history.path.name}")
        root.geometry("820x640")
        root.minsize(620, 500)
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=14, pady=(14, 6))
        submission = ttk.Frame(tabs, padding=20)
        analysis = ttk.Frame(tabs, padding=12)
        tabs.add(submission, text="Submit result")
        tabs.add(analysis, text="Analysis")
        superlatives = ttk.Frame(tabs, padding=12)
        tabs.add(superlatives, text="Superlatives")

        award_colors = (
            ("Biggest Krill", "#B78A2D", "#FFF1C9"),
            ("Littlest Krill", "#6884A4", "#E8F1FA"),
            ("Cleanest of Sweeps", "#4D8C78", "#DFF3EB"),
            ("Most Dives", "#527D9A", "#E0F0FA"),
            ("Deep Cut Collector", "#A75E4D", "#FBE6DF"),
            ("Booboo the Fool", "#9C5A88", "#F7E2F1"),
        )

        superlatives.columnconfigure(0, weight=1, uniform="award")
        superlatives.columnconfigure(1, weight=1, uniform="award")
        self.award_cards = {}

        for index, (title, border, tint) in enumerate(award_colors):
            row, column = divmod(index, 2)
            card = tk.Frame(
                superlatives, bg="white",
                highlightbackground=border, highlightthickness=2,
            )
            card.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)

            tk.Label(
                card, text=title, bg=tint, fg="#222222",
                font=("Arial", 12, "bold"), pady=7,
            ).pack(fill="x")

            record = tk.Label(
                card, bg="white", fg="#222222", font=("Arial", 10),
                wraplength=235, justify="center", padx=10, pady=10,
            )
            record.pack(fill="both", expand=True)
            self.award_cards[title] = record

        submission.columnconfigure(1, weight=1)
        ttk.Label(submission, text="Player").grid(row=0, column=0, sticky="w", pady=6)
        self.player_menu = ttk.Combobox(submission, textvariable=self.player, state="readonly")
        self.player_menu.grid(row=0, column=1, sticky="ew", padx=10)
        ttk.Button(submission, text="Add player", command=self.add_player).grid(row=0, column=2)
        for row, (label, value) in enumerate(
            (("Puzzle #", self.puzzle), ("Total score", self.score), ("Answers (optional)", self.answers)), 1
        ):
            ttk.Label(submission, text=label).grid(row=row, column=0, sticky="w", pady=6)
            field = ttk.Entry(submission, textvariable=value)
            field.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(10, 0))
            field.bind("<Return>", self.submit)

        ttk.Label(
            submission, text="Enter the fields or paste a result from your group chat."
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
                              width=27)
        picker.pack(side="left", padx=(6, 18))
        picker.bind("<<ComboboxSelected>>", self.update_chart)
        ttk.Label(filters, text="Players").pack(side="left")
        self.selected_players = {}
        self.player_filter_label = tk.StringVar(root, value="All players")
        player_picker = ttk.Menubutton(
            filters, textvariable=self.player_filter_label, width=18
        )
        player_picker.pack(side="left", padx=6)
        self.chart_player_menu = tk.Menu(player_picker, tearoff=False)
        player_picker.configure(menu=self.chart_player_menu)
        ttk.Button(filters, text="Refresh", command=self.refresh).pack(side="right")

        self.puzzle_range = (None, None)
        self.lower_puzzle = tk.StringVar(root)
        self.upper_puzzle = tk.StringVar(root)
        range_controls = ttk.Frame(analysis)
        range_controls.pack(fill="x", pady=(0, 8))

        for label, value in (
            ("From puzzle #", self.lower_puzzle),
            ("Through puzzle #", self.upper_puzzle),
        ):
            ttk.Label(range_controls, text=label).pack(side="left")
            entry = ttk.Entry(range_controls, textvariable=value, width=8)
            entry.pack(side="left", padx=(6, 12))
            entry.bind("<Return>", self.apply_puzzle_range)

        ttk.Button(range_controls, text="Apply", command=self.apply_puzzle_range).pack(side="left")
        ttk.Button(range_controls, text="Clear", command=self.clear_puzzle_range).pack(
            side="left", padx=6
        )

        error_controls = ttk.Frame(analysis)
        error_controls.pack(fill="x", pady=(0, 8))

        self.average_error = tk.StringVar(root, value="Standard deviation")
        ttk.Label(error_controls, text="Average score error bars").pack(side="left")
        error_picker = ttk.Combobox(
            error_controls,
            textvariable=self.average_error,
            values=("Standard deviation", "95% confidence interval"),
            state="readonly",
            width=24,
        )
        error_picker.pack(side="left", padx=6)
        error_picker.bind("<<ComboboxSelected>>", self.update_chart)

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
        self.players = sorted(players, key=str.casefold)
        self.results = results
        self.player_colors = {
            name: PLAYER_PALETTE[index % len(PLAYER_PALETTE)]
            for index, name in enumerate(players)
        }

        self.player_menu.configure(values=self.players)
        if chosen_player not in self.players:
            self.player.set(self.players[0] if len(self.players) == 1 else "")
        self.rebuild_player_menu()
        self.update_chart()
        self.update_superlatives()

    def rebuild_player_menu(self):
        previous = self.selected_players
        self.selected_players = {}
        self.chart_player_menu.delete(0, "end")
        self.chart_player_menu.add_command(label="All players", command=self.select_all_players)
        self.chart_player_menu.add_separator()

        for name in self.players:
            checked = previous[name].get() if name in previous else False
            selected = tk.BooleanVar(self.root, value=checked)
            self.selected_players[name] = selected
            self.chart_player_menu.add_checkbutton(
                label=name, variable=selected, command=self.update_chart
            )

    def select_all_players(self):
        for selected in self.selected_players.values():
            selected.set(False)
        self.update_chart()

    def apply_puzzle_range(self, _event=None):
        lower_text = self.lower_puzzle.get().strip()
        upper_text = self.upper_puzzle.get().strip()
        try:
            lower = int(lower_text) if lower_text else None
            upper = int(upper_text) if upper_text else None
            for bound in (lower, upper):
                if bound is not None and bound < 1:
                    raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid puzzle range",
                "Enter a positive whole number or leave the box blank.",
                parent=self.root,
            )
            return

        if lower is not None and upper is not None and lower > upper:
            messagebox.showerror(
                "Invalid puzzle range",
                "From puzzle # must be less than or equal to Through puzzle #.",
                parent=self.root,
            )
            return

        self.puzzle_range = (lower, upper)
        self.update_chart()

    def clear_puzzle_range(self):
        self.lower_puzzle.set("")
        self.upper_puzzle.set("")
        self.apply_puzzle_range()

    def update_chart(self, _event=None):
        selected_names = set()
        for name, selected in self.selected_players.items():
            if selected.get():
                selected_names.add(name)

        if not selected_names:
            self.player_filter_label.set("All players")
        elif len(selected_names) == 1:
            self.player_filter_label.set(next(iter(selected_names)))
        else:
            self.player_filter_label.set(f"{len(selected_names)} players")

        lower, upper = self.puzzle_range
        visible_results = []
        for row in self.results:
            if selected_names and row.player not in selected_names:
                continue
            if lower is not None and row.puzzle < lower:
                continue
            if upper is not None and row.puzzle > upper:
                continue
            visible_results.append(row)

        draw(self.figure, visible_results, self.view.get(), player_colors=self.player_colors, average_error=self.average_error.get())
        self.canvas.toolbar.update()
        self.canvas.draw_idle()

    def update_superlatives(self):
        records = {}
        for award, player, record in award_rows(self.results):
            text = f"{player} — {record}" if player else record
            records.setdefault(award, []).append(text)

        for award, card in self.award_cards.items():
            lines = records.get(award, ["No results yet"])
            card.configure(text="\n".join(lines))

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
            data = self.history.save_result(result)
        except DuplicateResult as error:
            messagebox.showerror("Duplicate result", str(error), parent=self.root)
            return
        except ValueError as error:
            messagebox.showerror("Invalid result", str(error), parent=self.root)
            return
        except WORKBOOK_ERRORS as error:
            self.workbook_error(error)
            return
        self.set_data(*data)
        self.clear_fields()
        self.status.set(f"Saved {player}'s result for puzzle #{puzzle} to {self.history.path.name}.")


def choose_history(root):
    file_options = {
        "parent": root,
        "initialdir": str(Path(__file__).resolve().parent),
        "filetypes": [("Excel workbook", "*.xlsx")],
    }

    while True:
        open_existing = messagebox.askyesnocancel(
            "Choose a Krillion workbook",
            "Open an existing workbook?\n\n"
            "Yes: Open an existing workbook\n"
            "No: Create a new workbook",
            parent=root,
        )
        if open_existing is None:
            return None

        if open_existing:
            filename = filedialog.askopenfilename(title="Open a Krillion workbook", **file_options)
        else:
            filename = filedialog.asksaveasfilename(
                title="Create a Krillion workbook", defaultextension=".xlsx", **file_options
            )
        if not filename:
            continue

        path = Path(filename)
        if path.suffix.lower() != ".xlsx":
            messagebox.showerror("Invalid file", "Choose an .xlsx file.", parent=root)
            continue

        history = History(path)
        try:
            if open_existing:
                if not path.is_file():
                    raise FileNotFoundError(path)
                history.read()
            else:
                history.create()
        except WORKBOOK_ERRORS as error:
            messagebox.showerror(
                "Could not use workbook",
                f"Choose a Krillion Tracker workbook or create a new one.\n\n{error}",
                parent=root,
            )
            continue
        return history


def main():
    root = tk.Tk()
    root.withdraw()
    history = choose_history(root)
    if history is None:
        root.destroy()
        return

    KrillionTracker(root, history)
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()
