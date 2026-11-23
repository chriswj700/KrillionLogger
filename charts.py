"""Draw the three views from the saved Krillion results."""

from collections import Counter, defaultdict

from matplotlib.ticker import MaxNLocator
from matplotlib.lines import Line2D
from matplotlib import rcParams
import numpy as np

from result import answer_label, answer_symbols, answer_type


VIEWS = ("Answer frequencies", "Average scores", "Score timeline")

pastel_colors = [ #Color palette matched to the pastel colors used in the Krillion emojis.
    "#B8BCC6",  # ⬛ Soft slate gray
    "#CDEEFF",  # 🫧 Icy blue
    "#F5ACC2",  # 🤡 Rosy pink
    "#563CB3",  # 🐟 Seafoam green
    "#F4AE91",  # 🏮 Warm coral
    "#3C3447",  # 🦑 Soft lavender
    "#F7DF91",  # 🌟 Pastel gold
]


rcParams.update({
    "font.family": "Arial",
    "axes.spines.top": True,
    "axes.spines.right": True,
    "axes.spines.bottom": True,
    "axes.spines.left": True,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
})



def draw(figure, results, view, player=None):
    figure.clear()
    axes = figure.add_subplot()
    grouped = defaultdict(list)
    for row in results:
        if player is None or row.player == player:
            grouped[row.player].append(row)

    if not grouped:
        axes.set_axis_off()
        axes.text(
            0.5, 0.5, "No saved results for this selection.",
            transform=axes.transAxes, ha="center", va="center",
        )
        return

    axes.set_title(view)
    axes.set_axisbelow(True)
    axes.spines[["top", "right"]].set_visible(True)

    if view == "Answer frequencies":
        counts = Counter()
        for rows in grouped.values():
            for row in rows:
                for symbol in answer_symbols(row.answers):
                    counts[answer_type(symbol)] += 1

        tier_order = (
            "Miss", "Plankton", "Too Clever", "Schooler",
            "Rare", "Deep Cut", "One in a Krillion",
        )
        tier_color = dict(zip(tier_order, pastel_colors))
        tier_rank = {label: rank for rank, label in enumerate(tier_order)}

        symbols = sorted(
            counts,
            key=lambda symbol: tier_rank.get(answer_label(symbol), -1),
        )
        labels = [answer_label(symbol) for symbol in symbols]
        totals = [counts[symbol] for symbol in symbols]
        colors = [tier_color.get(label, "#B8BCC6") for label in labels]

        axes.barh(labels, totals, color=colors, edgecolor="black")
        axes.set_xlabel("Occurrences")
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.grid(axis="x", alpha=0.25)
    elif view == "Average scores":
        names = sorted(grouped, key=str.casefold)
        averages = [float(np.mean([row.score for row in grouped[name]])) for name in names]
        std_devs = [float(np.std([row.score for row in grouped[name]])) for name in names]
        labels = [f"{name} (n={len(grouped[name])})" for name in names]
        axes.bar(labels, averages, color=winner_and_loser_define(averages), yerr=std_devs, capsize=5, edgecolor="black")
        axes.annotate(
            "Error bars show standard deviation",
            xy=(0.5, 0), xycoords="axes fraction", xytext=(0, -30), textcoords="offset points",
            ha="center", va="top", fontsize="small", color="gray",
        )
        axes.invert_yaxis()
        axes.set_xlabel("Mean score")
        axes.grid(axis="x", alpha=0.25)
        legend_elements = [
            Line2D([0], [0], color="#F7DF91", lw=4, label="Big Krill"),
            Line2D([0], [0], color="#221F20", lw=4, label="Lil Krill"),
        ]
        legend = axes.legend(handles=legend_elements, loc="lower right", frameon=False)
    else:
        for name in sorted(grouped, key=str.casefold):
            rows = sorted(grouped[name], key=lambda row: row.puzzle)
            axes.plot(
                [row.puzzle for row in rows], [row.score for row in rows],
                marker="o", markersize=4, label=name,
            )
        axes.set_xlabel("Puzzle number")
        axes.set_ylabel("Score")
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.ticklabel_format(axis="x", style="plain", useOffset=False)
        axes.grid(alpha=0.25)
        if len(grouped) > 1:
            axes.legend()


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