from datetime import date

from build import shares, streaks

days = {"2026-12-01": 1, "2026-12-02": 4, "2026-12-03": 1, "2026-12-23": 2, "2026-12-24": 1}
assert streaks(days, date(2026, 12, 25)) == (2, 3)  # heute noch ohne Commit
assert streaks(days, date(2026, 12, 26)) == (0, 3)
assert streaks({}, date(2026, 12, 25)) == (0, 0)

cells = shares({"A": 1, "B": 1, "C": 1, "D": 1, "E": 1, "F": 1, "G": 1})
assert sum(n for *_, n in cells) == 100 and cells[-1][0] == "Andere"
print("ok")
