import config
import storage
from analysis import (build_report, calculate_by_day, find_windows, fmt_time,
                      metrics, suggest_moves)

from flask import Flask, Response, redirect, render_template_string, request, url_for

app = Flask(__name__)

PAGE = """
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Загрузка недели — анализ учебной нагрузки</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<style>
  body { font-family: system-ui, sans-serif; background: #f3f4f6; margin: 0; color: #111827; }
  .wrap { max-width: 860px; margin: 0 auto; padding: 24px; }
  h1 { font-size: 24px; margin: 8px 0 20px; }
  .card { background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 20px;
          box-shadow: 0 1px 3px rgba(0,0,0,.1); }
  h2 { font-size: 17px; margin: 0 0 12px; }
  .add, .profile { display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end; }
  .field { display: flex; flex-direction: column; gap: 4px; }
  label { font-size: 13px; color: #4b5563; }
  input, select { padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 15px; }
  button { padding: 9px 16px; border: 0; border-radius: 8px; background: #2563eb;
           color: #fff; font-size: 15px; cursor: pointer; }
  button.danger { background: #dc2626; }
  button.small { padding: 4px 10px; font-size: 13px; background: #9ca3af; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #e5e7eb; font-size: 14px; }
  th { color: #6b7280; font-weight: 600; }
  .pill { padding: 2px 10px; border-radius: 999px; font-size: 12px; white-space: nowrap; }
  .pill.over { background: #fee2e2; color: #b91c1c; }
  .pill.ok   { background: #dcfce7; color: #166534; }
  .pill.none { background: #e5e7eb; color: #4b5563; }
  .total { font-size: 18px; font-weight: 600; margin-bottom: 10px; }
  pre.report { background: #0f172a; color: #e2e8f0; padding: 16px; border-radius: 8px;
               overflow-x: auto; font-size: 13px; line-height: 1.5; }
  a.dl { display: inline-block; margin-top: 10px; color: #2563eb; text-decoration: none; }
  a.dl:hover { text-decoration: underline; }
  .err { background: #fee2e2; color: #b91c1c; padding: 10px 14px; border-radius: 8px; margin-bottom: 16px; }
  .empty { color: #6b7280; font-size: 14px; }
  .muted { color: #6b7280; font-size: 13px; margin-top: 6px; }
  details summary { cursor: pointer; color: #2563eb; margin: 10px 0; }
</style>
</head>
<body>
<div class="wrap">
  <h1>📚 Загрузка недели</h1>

  {% if err %}<div class="err">{{ err }}</div>{% endif %}

  <div class="card">
    <h2>Профиль нормы нагрузки</h2>
    <form class="profile" method="post" action="{{ url_for('set_profile') }}">
      <div class="field">
        <label for="profile">Кому соответствует расписание</label>
        <select id="profile" name="profile">
          {% for key, p in profiles.items() %}
            <option value="{{ key }}" {% if key == current_profile %}selected{% endif %}>{{ p.label }}</option>
          {% endfor %}
        </select>
      </div>
      <button type="submit">Сохранить</button>
    </form>
    <p class="muted">Недельные нормы — по СанПиН 1.2.3685-20 и норме 36 ак. ч в неделю
    для студентов. Дневной порог = недельная норма / 6 учебных дней.</p>
  </div>

  <div class="card">
    <h2>Добавить предмет</h2>
    <form class="add" method="post" action="{{ url_for('add') }}">
      <div class="field">
        <label for="name">Предмет</label>
        <input id="name" name="name" required placeholder="Например, Алгебра">
      </div>
      <div class="field">
        <label for="day">День</label>
        <select id="day" name="day">
          {% for d in days %}<option value="{{ loop.index }}">{{ d }}</option>{% endfor %}
        </select>
      </div>
      <div class="field">
        <label for="start">Начало</label>
        <select id="start" name="start">
          {% for h in range(8, 20) %}<option value="{{ h }}">{{ h }}:00</option>{% endfor %}
        </select>
      </div>
      <div class="field">
        <label for="hours">Длительность, ч</label>
        <input id="hours" name="hours" type="number" min="1" max="12" value="1" required>
      </div>
      <div class="field">
        <label for="type">Тип занятия</label>
        <select id="type" name="type">
          <option value="lecture">Лекция</option>
          <option value="seminar">Семинар</option>
          <option value="self">Сам. работа</option>
        </select>
      </div>
      <div class="field">
        <label for="complexity">Сложность</label>
        <select id="complexity" name="complexity">
          <option value="low">Низкая</option>
          <option value="mid" selected>Средняя</option>
          <option value="high">Высокая</option>
        </select>
      </div>
      <button type="submit">Добавить</button>
    </form>
  </div>

  <div class="card">
    <h2>Расписание</h2>
    {% if schedule %}
      <table>
        <tr><th>Предмет</th><th>День</th><th>Время</th><th>Часы</th><th>Тип</th><th>Сложность</th><th></th></tr>
        {% for r in schedule %}
          <tr>
            <td>{{ r.name }}</td>
            <td>{{ days[r.day] }}</td>
            <td>{{ r.time }}</td>
            <td>{{ r.hours }} ч</td>
            <td>{{ r.type_label }}</td>
            <td>{{ r.complexity_label }}</td>
            <td>
              <form method="post" action="{{ url_for('delete', idx=r.idx) }}" style="display:inline">
                <button class="small" type="submit">Удалить</button>
              </form>
            </td>
          </tr>
        {% endfor %}
      </table>
      <form method="post" action="{{ url_for('clear') }}" style="margin-top:12px">
        <button class="danger" type="submit">Очистить всё</button>
      </form>
    {% else %}
      <p class="empty">Пока пусто — добавьте первый предмет выше.</p>
    {% endif %}
  </div>

  <div class="card">
    <h2>Нагрузка по дням (взвешенная)</h2>
    <p class="total">Всего взвешенных часов в неделю: {{ total }}</p>
    {% if weekly_overload %}
      <p class="err">Недельная норма ({{ max_weekly }} ч) превышена — сократите общую нагрузку.</p>
    {% endif %}
    <table>
      <tr><th>День</th><th>Взвешенные часы</th><th>Статус</th></tr>
      {% for h in totals %}
        <tr>
          <td>{{ days[loop.index0] }}</td>
          <td>{{ '%.1f'|format(h) }}</td>
          <td>
            {% if h == 0 %}<span class="pill none">нет занятий</span>
            {% elif h > max_daily %}<span class="pill over">перегруз</span>
            {% else %}<span class="pill ok">норма</span>{% endif %}
          </td>
        </tr>
      {% endfor %}
    </table>
    <div style="margin-top:16px"><canvas id="chart"></canvas></div>
  </div>

  <div class="card">
    <h2>Окна — непрерывные свободные интервалы ≥ 90 минут</h2>
    {% if windows %}
      <ul>
        {% for w in windows %}
          <li>{{ days[w.0] }}: {{ w.1 }}–{{ w.2 }} ({{ w.3 }} ч)</li>
        {% endfor %}
      </ul>
    {% else %}
      <p class="empty">Непрерывных окон нет — между занятиями редко бывает блок от 1,5 часов.</p>
    {% endif %}
  </div>

  <div class="card">
    <h2>Аналитика и рекомендации</h2>
    <p class="total">Индекс сбалансированности: {{ before.balance }} из 1</p>
    <p class="muted">Считается как 1 − коэффициент вариации нагрузки по дням:
    чем ровнее распределение, тем выше индекс.</p>
    {% if moves %}
      <p><b>Предложенные перестановки</b> (снимают перегруз):</p>
      <ul>
        {% for mv in moves %}<li>{{ mv.name }}: {{ mv.from }} → {{ mv.to }}</li>{% endfor %}
      </ul>
      <details>
        <summary>Показать улучшение</summary>
        <table>
          <tr><th>Метрика</th><th>Сейчас</th><th>После оптимизации</th></tr>
          <tr><td>Дней с перегрузом</td><td>{{ before.overload_days }}</td><td>{{ after.overload_days }}</td></tr>
          <tr><td>Макс. нагрузка за день, ч</td><td>{{ before.max_day }}</td><td>{{ after.max_day }}</td></tr>
          <tr><td>Индекс сбалансированности</td><td>{{ before.balance }}</td><td>{{ after.balance }}</td></tr>
          <tr><td>Часы «окон» ≥ 90 мин</td><td>{{ before.window_hours }}</td><td>{{ after.window_hours }}</td></tr>
        </table>
      </details>
    {% else %}
      <p class="empty">Перегруза по дням нет — перестановки не требуются.</p>
    {% endif %}
  </div>

  <div class="card">
    <h2>Отчёт</h2>
    <pre class="report">{{ report }}</pre>
    <a class="dl" href="{{ url_for('report_file') }}" download="report.txt">⬇ Скачать отчёт (report.txt)</a>
  </div>
</div>

<script>
  const days = {{ days | tojson }};
  const totals = {{ totals | tojson }};
  const maxDaily = {{ max_daily }};

  new Chart(document.getElementById('chart'), {
    type: 'bar',
    data: {
      labels: days,
      datasets: [
        {
          label: 'Взвешенные часы',
          data: totals,
          backgroundColor: totals.map(h => h > maxDaily ? '#dc2626' : '#2563eb'),
          borderRadius: 6
        },
        {
          type: 'line',
          label: 'Порог перегруза (' + maxDaily + ' ч)',
          data: days.map(() => maxDaily),
          borderColor: '#9ca3af',
          borderDash: [6, 6],
          pointRadius: 0
        }
      ]
    },
    options: { scales: { y: { beginAtZero: true } } }
  });
</script>
</body>
</html>
"""


@app.route("/")
def index():
    schedule = storage.load_schedule()
    profile = storage.load_profile()
    rows = [{
        "idx": i,
        "name": item["name"],
        "day": item["day"],
        "time": f"{fmt_time(item['start'])}–{fmt_time(item['start'] + item['hours'])}",
        "hours": item["hours"],
        "type_label": config.TYPE_LABELS.get(item["type"], "?"),
        "complexity_label": config.COMPLEXITY_LABELS.get(item["complexity"], "?"),
    } for i, item in enumerate(schedule)]
    windows = [(d, fmt_time(s), fmt_time(e), f"{e - s:.1f}")
               for d, s, e in (find_windows(schedule) if schedule else [])]
    before = metrics(schedule, profile)
    moves, _, _, after = suggest_moves(schedule, profile)
    report = build_report(schedule, profile, moves, before, after) if schedule else "Нет данных для отчёта."
    return render_template_string(
        PAGE,
        schedule=rows,
        totals=calculate_by_day(schedule),
        total=before["total"],
        days=config.DAYS,
        profiles=config.NORM_PROFILES,
        current_profile=next(k for k, v in config.NORM_PROFILES.items() if v is profile),
        max_daily=profile["max_daily"],
        max_weekly=profile["max_weekly"],
        weekly_overload=before["weekly_overload"],
        windows=windows,
        before=before,
        after=after,
        moves=moves,
        report=report,
        err=request.args.get("err"),
    )


@app.route("/profile", methods=["POST"])
def set_profile():
    storage.save_profile(request.form.get("profile", ""))
    return redirect(url_for("index"))


@app.route("/add", methods=["POST"])
def add():
    from analysis import has_overlap

    name = request.form.get("name", "").strip()
    if not name:
        return redirect(url_for("index", err="Введите название предмета."))
    try:
        day = int(request.form.get("day")) - 1
        start = int(request.form.get("start"))
        hours = int(request.form.get("hours"))
    except (TypeError, ValueError):
        return redirect(url_for("index", err="Нужно ввести число."))

    if not 0 <= day < len(config.DAYS):
        return redirect(url_for("index", err="День вне диапазона."))
    if not 1 <= hours <= 12:
        return redirect(url_for("index", err="Длительность должна быть от 1 до 12 часов."))
    if not config.DAY_START <= start < config.DAY_END:
        return redirect(url_for("index", err="Начало занятия — с 8:00 до 19:00."))

    item_type = request.form.get("type", "lecture")
    complexity = request.form.get("complexity", "mid")

    schedule = storage.load_schedule()
    if has_overlap(schedule, day, start, hours):
        return redirect(url_for("index", err=f"«{name}» пересекается с уже существующим занятием в этот день."))
    schedule.append({"name": name, "day": day, "start": start, "hours": hours,
                     "type": item_type, "complexity": complexity})
    storage.save_schedule(schedule)
    return redirect(url_for("index"))


@app.route("/delete/<int:idx>", methods=["POST"])
def delete(idx):
    schedule = storage.load_schedule()
    if 0 <= idx < len(schedule):
        schedule.pop(idx)
        storage.save_schedule(schedule)
    return redirect(url_for("index"))


@app.route("/clear", methods=["POST"])
def clear():
    storage.save_schedule([])
    return redirect(url_for("index"))


@app.route("/report")
def report_file():
    schedule = storage.load_schedule()
    profile = storage.load_profile()
    if schedule:
        before = metrics(schedule, profile)
        moves, _, _, after = suggest_moves(schedule, profile)
        text = build_report(schedule, profile, moves, before, after)
    else:
        text = build_report(schedule, profile)
    with open(config.REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    return Response(text, mimetype="text/plain; charset=utf-8")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
