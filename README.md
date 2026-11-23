# Krillion Tracker

A local desktop app for logging Krillion results from a group chat and comparing scores.

## Setup on Windows

Extract the ZIP to a folder where you can write files. Open PowerShell in the
extracted `Krillion_Tracker` folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Use Python 3.9 or newer with Tkinter installed. For later launches, run the
last command again. On macOS or Linux, use `python3 -m venv .venv` and replace
`.\.venv\Scripts\python.exe` with `./.venv/bin/python` in the last two commands.
Some Linux distributions package Tkinter separately as `python3-tk`.

## Log a result

1. Use **Add player** once per friend. Select the player from the dropdown
   for each submission.
2. Enter the puzzle number, total score, and row of answer symbols. To fill
   all three fields at once, copy a result like the one below and click
   **Paste result**.
3. Click **Submit**. **Cancel** clears the entry. Each player has one result
   per puzzle. Submitting changed data for the same player and puzzle asks
   for confirmation before replacing the old result.

```text
Krillion #128 🦐
275

🫧🐟🦑🏮🦑⬛🐟
```

## Workbook and charts

The first player or result you save updates `krillion_history.xlsx` beside
`app.py`. Keep this file to retain your history. The app rebuilds the workbook
when it saves, so use a copy for your own Excel edits or formulas. If Excel
locks the workbook, close the workbook and retry the submission.

| Worksheet | Contents |
| --- | --- |
| All Results | Each player's puzzle number, score, answer sequence, and save time in UTC |
| Players | Roster and the corresponding history tab for each player |
| Answers | One row per symbol, with its position in the answer sequence |
| Player tabs | One worksheet per player's history, ordered by puzzle number |

In **Analysis**, select a chart and either the whole group or one player.
**Answer frequencies** counts individual symbols. **Average scores** shows the
arithmetic mean and number of entries per player. **Score timeline** plots
scores against puzzle numbers, so backfilled results appear in sequence.
The chart toolbar's save button exports the current figure.
