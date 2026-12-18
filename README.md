# Krillion Tracker

## First-time setup on Windows

Install 64-bit Python 3.13 for Windows from python.org. Extract the ZIP and open
PowerShell in the folder containing `app.py`.

```powershell
py -3.13 -m venv .venv-win
.\.venv-win\Scripts\python.exe -m pip install --upgrade pip
.\.venv-win\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
```

Double-click **Launch Krillion.bat** to start. From Git Bash, run `bash launch.sh`.
You can also run `.\.venv-win\Scripts\python.exe app.py` from PowerShell.

## Workbooks and results

At startup, choose **Yes** to open an existing Krillion workbook or **No** to
create a new one. Use one workbook per group. The title bar shows which workbook
is open. Close the workbook in Excel before saving new results from the app.

Add players on **Submit result**. Enter a puzzle number and score, or use **Paste
result** with the two or three lines from a Krillion share. The answer row is
optional. Each player can submit once per puzzle. The workbook contains
**All Results**, **Players**, **Answers**, and one results sheet per player.

## Analysis and superlatives

Choose the answer-frequency bars or pie, average scores, or the score timeline.
Use the **Players** menu to select one or several players, or select **All
players**. Enter either or both puzzle bounds and click **Apply**. Both bounds
are inclusive. **Clear** resets the range. Charts use results with answer symbols.

**Superlatives** use the entire workbook. Biggest and Littlest Krill show
the highest and lowest scores with puzzle numbers. Cleanest of Sweeps counts
dives with seven correct answers. Most Dives counts logged puzzles. Deep Cut
Collector and Booboo the Fool count Deep Cut and Too Clever answers,
respectively. The tab lists all tied winners.
