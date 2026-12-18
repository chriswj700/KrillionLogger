"""Draw charts for the selected Krillion results."""

from collections import Counter, defaultdict

from matplotlib import rc_context
from matplotlib.ticker import MaxNLocator
import numpy as np
from matplotlib.lines import Line2D

from scipy.stats import t


from result import answer_label, answer_symbols


FREQUENCIES = "Answer frequencies"
FREQUENCY_PIE = "Answer frequencies (pie)"
AVERAGES = "Average scores"
TIMELINE = "Score timeline"
VIEWS = (FREQUENCIES, FREQUENCY_PIE, AVERAGES, TIMELINE)

# Bottom to top on the horizontal bar chart.
TIER_COLORS = {
    "Miss": "#B8BCC6",
    "Plankton": "#CDEEFF",
    "Too Clever": "#F5ACC2",
    "Schooler": "#A8DEC8",
    "Rare": "#C9B4E8",
    "Deep Cut": "#F4AE91",
    "One in a Krillion": "#F7DF91",
}

PLAYER_PALETTE = (
    "#0072B2", "#D55E00", "#009E73", "#CC79A7",
    "#E69F00", "#56B4E9", "#8C5C42", "#000000",
)

STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "axes.spines.top": True,
    "axes.spines.right": True,
    "axes.spines.bottom": True,
    "axes.spines.left": True,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.bottom": True,
    "ytick.left": True,
}


def draw(figure, results, view, player=None, *, player_colors=None, average_error="Standard deviation"):
    grouped = defaultdict(list)
    for row in results:
        if row.answers and (player is None or row.player == player):
            grouped[row.player].append(row)

    if player_colors is None:
        player_colors = {
            name: PLAYER_PALETTE[index % len(PLAYER_PALETTE)]
            for index, name in enumerate(sorted(grouped, key=str.casefold))
        }

    with rc_context(STYLE):
        figure.clear()
        axes = figure.add_subplot()
        axes.set_title(view)
        axes.set_axisbelow(True)

        if not grouped:
            axes.set_axis_off()
            axes.text(0.5, 0.5, "No plottable results for this selection.",
                      transform=axes.transAxes, ha="center", va="center")
        elif view in (FREQUENCIES, FREQUENCY_PIE):
            draw_frequencies(axes, grouped, view)
        elif view == AVERAGES:
            names = sorted(grouped, key=str.casefold)
            averages = []
            labels = []
            errors = []
            show_ci = average_error == "95% confidence interval"

            for name in names:
                scores = [row.score for row in grouped[name]]
                n = len(scores)
                averages.append(float(np.mean(scores)))
                labels.append(f"{name} (n={n})")

                if show_ci:
                    if n < 2:
                        errors.append(np.nan)
                    else:
                        standard_error = np.std(scores, ddof=1) / np.sqrt(n)
                        errors.append(t.ppf(0.975, df=n - 1) * standard_error)
                else:
                    errors.append(float(np.std(scores)))

            axes.bar(
                labels, averages,
                color=winner_and_loser_define(averages),
                yerr=errors if np.isfinite(errors).any() else None,
                capsize=5, edgecolor="black",
            )
            axes.annotate(
                "Error bars show standard deviation",
                xy=(0.5, 0), xycoords="axes fraction",
                xytext=(0, -30), textcoords="offset points",
                ha="center", va="top", fontsize="small", color="gray",
            )
            axes.invert_yaxis()
            axes.set_xlabel("Mean score")
            axes.grid(axis="x", alpha=0.25)
            axes.legend(
                handles=[
                    Line2D([0], [0], color="#F7DF91", lw=4, label="Big Krill"),
                    Line2D([0], [0], color="#221F20", lw=4, label="Lil Krill"),
                ],
                loc="lower right", frameon=False,
            )
        elif view == TIMELINE:
            for name in sorted(grouped, key=str.casefold):
                rows = sorted(grouped[name], key=lambda row: row.puzzle)
                axes.plot(
                    [row.puzzle for row in rows], [row.score for row in rows],
                    marker="o", markersize=4, label=name, color=player_colors[name],
                )
            axes.set_xlabel("Puzzle number")
            axes.set_ylabel("Score")
            axes.xaxis.set_major_locator(MaxNLocator(integer=True))
            axes.ticklabel_format(axis="x", style="plain", useOffset=False)
            if len(grouped) > 1:
                axes.legend()


def draw_frequencies(axes, grouped, view):
    counts = Counter()
    for rows in grouped.values():
        for row in rows:
            for symbol in answer_symbols(row.answers):
                counts[answer_label(symbol)] += 1

    labels = sorted(counts.keys() - TIER_COLORS.keys())
    labels.extend(label for label in TIER_COLORS if label in counts)
    totals = [counts[label] for label in labels]
    colors = [TIER_COLORS.get(label, "#D9D9D9") for label in labels]

    if view == FREQUENCY_PIE:
        wedges, _, _ = axes.pie(
            totals, colors=colors, startangle=90, autopct="%1.0f%%",
            wedgeprops={"edgecolor": "black", "linewidth": 0.8},
        )
        legend_labels = [f"{label} ({counts[label]})" for label in labels]
        axes.legend(wedges, legend_labels, loc="upper center",
                    bbox_to_anchor=(0.5, -0.03), ncol=2, frameon=False)
    else:
        axes.barh(labels, totals, color=colors, edgecolor="black")
        axes.set_xlabel("Occurrences")
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))


def winner_and_loser_define(results):
    """Return the player with the highest total score, or None if no results. Takes 
    a list of averages, finds the highest and lowest, and gives them special colors. Returns list of colors for each average."""

    if not results:
        return []
    max_index = results.index(max(results))
    min_index = results.index(min(results))
    colors = ["#B8BCC6"] * len(results)
    colors[max_index] = "#F7DF91"  # Pastel gold for the highest average
    colors[min_index] = "#221F20"  # Gray for lowest average
    return colors