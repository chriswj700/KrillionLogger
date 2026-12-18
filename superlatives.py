"""Summarize records for the full workbook."""

from collections import Counter

from result import answer_label, answer_symbols


CORRECT_TIERS = {"Plankton", "Too Clever", "Schooler", "Rare", "Deep Cut", "One in a Krillion"}


def award_rows(results):
    if not results:
        return []

    awards = []
    highest = max(row.score for row in results)
    lowest = min(row.score for row in results)
    for award, score in (("Biggest Krill", highest), ("Littlest Krill", lowest)):
        for row in results:
            if row.score == score:
                awards.append((award, row.player, f"{score} points on puzzle #{row.puzzle}"))

    dives = Counter()
    sweeps = Counter()
    deep_cuts = Counter()
    clown_answers = Counter()

    for row in results:
        dives[row.player] += 1
        tiers = [answer_label(symbol) for symbol in answer_symbols(row.answers)]
        if len(tiers) == 7 and len(set(tiers)) == 1:
            sweeps[row.player] += 1
        deep_cuts[row.player] += tiers.count("Deep Cut")
        clown_answers[row.player] += tiers.count("Too Clever")

    for award, counts, unit in (
        ("Cleanest of Sweeps", sweeps, "Most Matching Dives"),
        ("Most Dives", dives, "Puzzles Logged"),
        ("Deep Cut Collector", deep_cuts, "Deep Cut answers"),
        ("Booboo the Fool", clown_answers, "Absolute Clown Answers"),
    ):
        best = max(counts.values(), default=0)
        if best == 0:
            awards.append((award, "", f"0 {unit}"))
            continue
        for name in sorted(counts, key=str.casefold):
            if counts[name] == best:
                awards.append((award, name, f"{best} {unit}"))

    return awards
