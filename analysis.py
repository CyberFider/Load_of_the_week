import math

from config import (COMPLEXITY_LABELS, COMPLEXITY_WEIGHTS, DAY_END, DAY_START,
                    DAYS, MIN_WINDOW, TYPE_LABELS, TYPE_WEIGHTS)


def weighted_hours(item):
    return (item["hours"]
            * TYPE_WEIGHTS.get(item["type"], 1.0)
            * COMPLEXITY_WEIGHTS.get(item["complexity"], 1.0))


def calculate_by_day(schedule):
    totals = [0.0] * len(DAYS)
    for item in schedule:
        totals[item["day"]] += weighted_hours(item)
    return totals


def intervals_per_day(schedule, day):
    return sorted(
        (item["start"], item["start"] + item["hours"])
        for item in schedule if item["day"] == day
    )


def has_overlap(schedule, day, start, hours, skip_idx=None):
    for idx, item in enumerate(schedule):
        if idx == skip_idx or item["day"] != day:
            continue
        if start < item["start"] + item["hours"] and item["start"] < start + hours:
            return True
    return False


def find_windows(schedule):
    windows = []
    for day in range(len(DAYS)):
        cursor = DAY_START
        for start, end in intervals_per_day(schedule, day):
            if start - cursor >= MIN_WINDOW:
                windows.append((day, cursor, start))
            cursor = max(cursor, end)
        if DAY_END - cursor >= MIN_WINDOW:
            windows.append((day, cursor, DAY_END))
    return windows


def coefficient_of_variation(totals):
    n = len(totals)
    mean = sum(totals) / n
    if mean == 0:
        return 0.0
    variance = sum((h - mean) ** 2 for h in totals) / n
    return math.sqrt(variance) / mean


def metrics(schedule, profile):
    totals = calculate_by_day(schedule)
    windows = find_windows(schedule)
    cv = coefficient_of_variation(totals)
    return {
        "total": round(sum(totals), 1),
        "max_day": round(max(totals), 1) if totals else 0.0,
        "overload_days": sum(1 for h in totals if h > profile["max_daily"]),
        "weekly_overload": sum(totals) > profile["max_weekly"],
        "cv": round(cv, 3),
        "balance": round(max(0.0, 1 - cv), 3),
        "windows": len(windows),
        "window_hours": round(sum(e - s for _, s, e in windows), 1),
    }


def suggest_moves(schedule, profile):
    candidate = [dict(item) for item in schedule]
    before = metrics(candidate, profile)
    moves = []
    for _ in range(10):
        totals = calculate_by_day(candidate)
        over_days = [d for d, h in enumerate(totals) if h > profile["max_daily"]]
        if not over_days:
            break
        day = max(over_days, key=lambda d: totals[d])
        idxs = [i for i, item in enumerate(candidate) if item["day"] == day]
        if not idxs:
            break
        idx = max(idxs, key=lambda i: weighted_hours(candidate[i]))
        item = candidate[idx]
        target = None
        for d in sorted(range(len(DAYS)), key=lambda d: totals[d]):
            if (d != day
                    and not has_overlap(candidate, d, item["start"], item["hours"])
                    and totals[d] + weighted_hours(item) <= profile["max_daily"]):
                target = d
                break
        if target is None:
            break
        moves.append({"name": item["name"], "from": DAYS[day], "to": DAYS[target]})
        item["day"] = target
    after = metrics(candidate, profile)
    return moves, candidate, before, after


def fmt_time(h):
    minutes = round((h % 1) * 60)
    return f"{int(h):02d}:{minutes:02d}"


def build_report(schedule, profile, moves=None, before=None, after=None):
    totals = calculate_by_day(schedule)
    windows = find_windows(schedule)
    m = metrics(schedule, profile)
    lines = []
    lines.append("ОТЧЁТ: АНАЛИЗ УЧЕБНОЙ НАГРУЗКИ")
    lines.append("=" * 46)
    lines.append(f"Профиль нормы: {profile['label']}")
    lines.append(f"  Порог в день: {profile['max_daily']} ч (взвешенных)")
    lines.append(f"  Норма в неделю: {profile['max_weekly']} ч")
    lines.append("")
    lines.append("Методика:")
    lines.append("  Нагрузка взвешенная: часы * коэффициент типа занятия")
    lines.append(f"  ({TYPE_LABELS['lecture']}={TYPE_WEIGHTS['lecture']}, "
                 f"{TYPE_LABELS['seminar']}={TYPE_WEIGHTS['seminar']}, "
                 f"{TYPE_LABELS['self']}={TYPE_WEIGHTS['self']})")
    lines.append("  * коэффициент сложности предмета "
                 f"({COMPLEXITY_LABELS['low']}={COMPLEXITY_WEIGHTS['low']}, "
                 f"{COMPLEXITY_LABELS['mid']}={COMPLEXITY_WEIGHTS['mid']}, "
                 f"{COMPLEXITY_LABELS['high']}={COMPLEXITY_WEIGHTS['high']}).")
    lines.append("  «Окно» — непрерывный свободный интервал между занятиями")
    lines.append(f"  длительностью не менее {MIN_WINDOW:.1f} ч (90 минут).")
    lines.append("  Сбалансированность = 1 - коэффициент вариации нагрузки по дням.")
    lines.append("")

    lines.append(f"Всего взвешенных часов в неделю: {m['total']}")
    if m["weekly_overload"]:
        lines.append(f"ВНИМАНИЕ: недельная норма ({profile['max_weekly']} ч) превышена —")
        lines.append("  перестановками это не решается, рекомендуется сократить общую нагрузку.")
    lines.append("")
    lines.append("Нагрузка по дням:")
    for i, h in enumerate(totals):
        if h == 0:
            continue
        status = "ПЕРЕГРУЗ" if h > profile["max_daily"] else "норма"
        lines.append(f"  {DAYS[i]}: {h:.1f} ч (взв.) — {status}")
    lines.append("")

    if m["overload_days"]:
        lines.append("Перегруз в дни: " + ", ".join(
            DAYS[i] for i, h in enumerate(totals) if h > profile["max_daily"]))
    else:
        lines.append("Перегруза нет — дневная нагрузка в пределах нормы.")

    lines.append(f"Сбалансированность недели: {m['balance']} (вариация {m['cv']})")
    lines.append("")

    if windows:
        lines.append(f"«Окна» >= {MIN_WINDOW:.1f} ч (непрерывные свободные интервалы):")
        for day, start, end in windows:
            lines.append(f"  {DAYS[day]}: {fmt_time(start)}–{fmt_time(end)} ({end - start:.1f} ч)")
        lines.append(f"  Всего свободного времени в окнах: {m['window_hours']} ч")
    else:
        lines.append("Непрерывных окон длительностью >= 90 минут нет.")
    lines.append("")

    lines.append("Предметы:")
    for item in schedule:
        lines.append(
            f"  - {item['name']} ({DAYS[item['day']]}, {fmt_time(item['start'])}–"
            f"{fmt_time(item['start'] + item['hours'])}, {item['hours']} ч, "
            f"{TYPE_LABELS.get(item['type'], '?')}, сложность: "
            f"{COMPLEXITY_LABELS.get(item['complexity'], '?')})")

    if moves and before and after:
        lines.append("")
        lines.append("Рекомендация по оптимизации (проверяемое улучшение):")
        for move in moves:
            lines.append(f"  Перенести «{move['name']}»: {move['from']} -> {move['to']}")
        lines.append(f"  Метрики до:   перегруз-дней {before['overload_days']}, "
                     f"макс. день {before['max_day']} ч, сбалансированность {before['balance']}")
        lines.append(f"  Метрики после: перегруз-дней {after['overload_days']}, "
                     f"макс. день {after['max_day']} ч, сбалансированность {after['balance']}")

    return "\n".join(lines)
