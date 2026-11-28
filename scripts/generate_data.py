"""
Генерация данных для анализа сервиса юзабилити-тестов Mechaterra UX Lab.

Создаёт в папке data/ (запуск из корня репозитория: python scripts/generate_data.py):
  screens.csv    — экраны игры Mechaterra в двух версиях (A и B)
  elements.csv   — элементы интерфейса на экранах с координатами
  tasks.csv      — задания для тестеров и правильный путь кликов
  testers.csv    — тестеры: 120 школьников 10–15 лет и 20 взрослых
  sessions.csv   — результат каждого задания: успех, время, клики, ошибки
  clicks.csv     — каждый клик: время, координаты, элемент, правильный или нет
  sus.csv        — ответы на анкету SUS (10 вопросов, шкала 1–5)
  ux_issues.csv  — найденные проблемы интерфейса и стоимость их исправления

Все данные синтетические и генерируются с фиксированным seed, поэтому
результат воспроизводим. Допущения:
  - версия A — первый макет команды, версия B — исправленный макет;
  - успех задания зависит от навыка тестера (возраст, опыт программирования,
    игровые часы) и сложности экрана; у взрослых навык заметно выше;
  - промахи чаще всего приходятся на похожие или соседние элементы;
  - каждый школьник и взрослый проходит все 6 заданий на одной версии.
"""

from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

W, H = 1280, 720

# screen: (name, version) -> elements {id_suffix: (title, x, y, w, h)}
LAYOUT = {
    ("editor", "A"): {
        "tab_parts": ("Вкладка «Детали»", 20, 80, 140, 50),
        "btn_motor": ("Мотор", 40, 200, 60, 60),
        "btn_wheel": ("Колесо", 40, 280, 60, 60),
        "btn_gear": ("Шестерня (иконка)", 40, 360, 60, 60),
        "frame": ("Рама на сцене", 500, 250, 300, 200),
        "btn_rotate": ("Повернуть", 900, 600, 80, 80),
        "btn_test": ("Испытать", 1150, 640, 110, 60),
        "btn_menu": ("Меню", 20, 20, 50, 40),
    },
    ("editor", "B"): {
        "tab_parts": ("Вкладка «Детали»", 20, 80, 200, 60),
        "btn_motor": ("Мотор", 30, 190, 180, 70),
        "btn_wheel": ("Колесо", 30, 270, 180, 70),
        "btn_gear": ("Шестерня", 30, 350, 180, 70),
        "frame": ("Рама на сцене", 500, 250, 300, 200),
        "btn_rotate": ("Повернуть", 900, 600, 80, 80),
        "btn_test": ("Испытать", 1060, 620, 200, 80),
        "btn_menu": ("Меню", 20, 20, 60, 50),
    },
    ("blocks", "A"): {
        "cat_control": ("Категория «Управление»", 10, 100, 120, 40),
        "cat_motion": ("Категория «Движение»", 10, 150, 120, 40),
        "blk_repeat": ("Блок «повторять»", 150, 120, 160, 40),
        "blk_move": ("Блок «ехать вперёд»", 150, 180, 160, 40),
        "workspace": ("Рабочая область", 400, 100, 600, 500),
        "btn_run": ("Запуск (флажок)", 1200, 20, 50, 50),
        "btn_stop": ("Стоп", 1140, 20, 50, 50),
        "btn_trash": ("Корзина", 1200, 650, 60, 60),
    },
    ("blocks", "B"): {
        "cat_control": ("Категория «Управление»", 10, 100, 180, 60),
        "cat_motion": ("Категория «Движение»", 10, 170, 180, 60),
        "blk_repeat": ("Блок «повторять»", 210, 110, 180, 50),
        "blk_move": ("Блок «ехать вперёд»", 210, 180, 180, 50),
        "workspace": ("Рабочая область", 420, 100, 600, 500),
        "btn_run": ("Запустить", 1050, 20, 200, 70),
        "btn_stop": ("Стоп", 900, 20, 120, 70),
        "btn_trash": ("Корзина", 1200, 650, 60, 60),
    },
    ("menu", "A"): {
        "btn_play": ("Играть", 540, 300, 200, 80),
        "btn_shop": ("Магазин", 540, 400, 200, 80),
        "btn_garage": ("Гараж (иконка)", 1100, 620, 80, 80),
        "btn_settings": ("Настройки", 1200, 20, 60, 60),
        "mission1": ("Миссия 1", 200, 250, 250, 200),
        "mission2": ("Миссия 2", 500, 250, 250, 200),
    },
    ("menu", "B"): {
        "btn_play": ("Играть", 540, 260, 200, 80),
        "btn_garage": ("Гараж", 540, 360, 200, 80),
        "btn_shop": ("Магазин", 540, 460, 200, 80),
        "btn_settings": ("Настройки", 1200, 20, 60, 60),
        "mission1": ("Миссия 1", 200, 250, 250, 200),
        "mission2": ("Миссия 2", 500, 250, 250, 200),
    },
}
SCREEN_TITLES = {"editor": "Редактор роботов", "blocks": "Блочное программирование", "menu": "Главное меню"}

# task: screen, text, path, distractors(version) with weights, difficulty by version, time limit
TASKS = [
    ("T1", "editor", "Прикрепи мотор к раме", ["tab_parts", "btn_motor", "frame"],
     {"A": {"btn_gear": 5, "btn_wheel": 2, "btn_rotate": 1}, "B": {"btn_wheel": 2, "btn_gear": 1, "btn_rotate": 1}},
     {"A": 1.2, "B": 0.3}, 90),
    ("T2", "editor", "Запусти испытание робота", ["btn_test"],
     {"A": {"btn_rotate": 5, "btn_menu": 1}, "B": {"btn_rotate": 1, "btn_menu": 1}},
     {"A": 0.6, "B": 0.0}, 60),
    ("T3", "blocks", "Добавь блок «повторять» в программу", ["cat_control", "blk_repeat", "workspace"],
     {"A": {"cat_motion": 3, "blk_move": 3, "btn_trash": 1}, "B": {"cat_motion": 2, "blk_move": 1}},
     {"A": 1.0, "B": 0.4}, 90),
    ("T4", "blocks", "Запусти программу", ["btn_run"],
     {"A": {"btn_stop": 6, "btn_trash": 1}, "B": {"btn_stop": 1}},
     {"A": 0.5, "B": 0.0}, 60),
    ("T5", "menu", "Начни первую миссию", ["btn_play", "mission1"],
     {"A": {"btn_shop": 1, "mission2": 1}, "B": {"btn_shop": 1, "mission2": 1}},
     {"A": 0.2, "B": 0.1}, 60),
    ("T6", "menu", "Открой гараж", ["btn_garage"],
     {"A": {"btn_shop": 5, "btn_settings": 2}, "B": {"btn_shop": 1}},
     {"A": 0.9, "B": 0.2}, 60),
]


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


# ---------- screens and elements
screens, elements = [], []
screen_id = {}
for i, ((scr, ver), els) in enumerate(LAYOUT.items(), start=1):
    sid = f"S{i}"
    screen_id[(scr, ver)] = sid
    screens.append({"screen_id": sid, "screen": scr, "title": SCREEN_TITLES[scr], "version": ver, "width": W, "height": H})
    for key, (title, x, y, w, h) in els.items():
        elements.append({"element_id": f"{sid}_{key}", "screen_id": sid, "key": key, "title": title,
                         "x": x, "y": y, "w": w, "h": h})
screens_df = pd.DataFrame(screens)
elements_df = pd.DataFrame(elements)

tasks_df = pd.DataFrame([{"task_id": t, "screen": s, "text": txt, "optimal_clicks": len(p),
                          "target_path": " > ".join(p), "time_limit_s": lim}
                         for t, s, txt, p, _, _, lim in TASKS])

# ---------- testers
N_KIDS, N_ADULTS = 120, 20
testers = []
for i in range(N_KIDS):
    age = int(rng.integers(10, 16))
    exp = rng.choice(["нет", "Scratch", "текстовый язык"], p=[0.45, 0.4, 0.15] if age < 13 else [0.3, 0.4, 0.3])
    testers.append({"tester_id": f"P{i + 1:03d}", "group": "школьник", "age": age,
                    "grade": int(min(9, max(5, age - 5))),
                    "gaming_hours_week": int(np.clip(rng.normal(9, 4), 0, 30)),
                    "coding_experience": exp,
                    "device": rng.choice(["телефон", "планшет"], p=[0.75, 0.25]),
                    "version": "A" if i % 2 == 0 else "B"})
for i in range(N_ADULTS):
    testers.append({"tester_id": f"D{i + 1:03d}", "group": "взрослый", "age": int(rng.integers(19, 24)),
                    "grade": np.nan, "gaming_hours_week": int(np.clip(rng.normal(12, 5), 0, 40)),
                    "coding_experience": "текстовый язык",
                    "device": rng.choice(["телефон", "планшет"], p=[0.8, 0.2]),
                    "version": "A" if i % 2 == 0 else "B"})
testers_df = pd.DataFrame(testers)
testers_df = testers_df.sample(frac=1, random_state=7).reset_index(drop=True)
testers_df["grade"] = testers_df["grade"].astype("Int64")


def skill_of(t):
    if t["group"] == "взрослый":
        return 2.0 + rng.normal(0, 0.3)
    exp = {"нет": 0.0, "Scratch": 0.35, "текстовый язык": 0.6}[t["coding_experience"]]
    return 0.18 * (t["age"] - 12.5) + exp + 0.04 * (t["gaming_hours_week"] - 9) + rng.normal(0, 0.4) - 0.3


def point_in(el, spread=0.3):
    _, x, y, w, h = el
    cx = x + w / 2 + rng.normal(0, w * spread)
    cy = y + h / 2 + rng.normal(0, h * spread)
    return int(np.clip(cx, x, x + w)), int(np.clip(cy, y, y + h))


def hit(els, px, py):
    for key, (_, x, y, w, h) in els.items():
        if x <= px <= x + w and y <= py <= y + h:
            return key
    return None


# ---------- sessions and clicks
sessions, clicks = [], []
start = np.datetime64("2026-10-05")
sid_counter = 0
for _, t in testers_df.iterrows():
    skill = skill_of(t)
    ver = t["version"]
    day = start + np.timedelta64(int(rng.integers(0, 46)), "D")
    for task_id, scr, _, path, distr, diff, lim in TASKS:
        sid_counter += 1
        ses_id = f"R{sid_counter:04d}"
        d = diff[ver]
        els = LAYOUT[(scr, ver)]
        p_ok = sigmoid(1.6 + 1.2 * skill - 1.5 * d)
        success = rng.random() < p_ok
        lam = max(0.1, 0.5 + 1.6 * d - 0.5 * skill)
        errors = int(rng.poisson(lam)) + (int(rng.integers(2, 5)) if not success else 0)
        steps_done = len(path) if success else int(rng.integers(0, len(path)))
        if success:
            time_s = 3 + len(path) * 2.5 * np.exp(0.5 * d - 0.25 * skill) + errors * 1.8
            time_s *= rng.lognormal(0, 0.2)
            time_s = min(time_s, lim - 1)
            gave_up = 0
        else:
            gave_up = int(rng.random() < 0.6)
            time_s = rng.uniform(0.45 * lim, lim) if gave_up else lim
        hints = int(errors >= 3 and rng.random() < 0.5)

        seq = []
        err_left = errors
        for k in range(steps_done):
            share = 0.6 if success else 0.4
            n_err = err_left if (success and k == steps_done - 1) else int(rng.binomial(err_left, share))
            err_left -= n_err
            seq += [(None, k)] * n_err + [(path[k], k)]
        seq += [(None, min(steps_done, len(path) - 1))] * err_left
        total = len(seq)
        times = np.sort(rng.uniform(1.0, time_s, total)) if total else []
        for n, ((target, k), tt) in enumerate(zip(seq, times), start=1):
            if target is not None:
                px, py = point_in(els[target])
            else:
                goal = path[k]
                while True:
                    r = rng.random()
                    if r < 0.65:
                        keys = list(distr[ver].keys())
                        wts = np.array(list(distr[ver].values()), float)
                        px, py = point_in(els[rng.choice(keys, p=wts / wts.sum())], 0.35)
                    elif r < 0.9:
                        _, x, y, w, h = els[goal]
                        px = int(np.clip(x + w / 2 + rng.normal(0, w * 0.5 + 40), 0, W - 1))
                        py = int(np.clip(y + h / 2 + rng.normal(0, h * 0.5 + 40), 0, H - 1))
                    else:
                        px, py = int(rng.integers(0, W)), int(rng.integers(0, H))
                    if hit(els, px, py) != goal:
                        break
            key = hit(els, px, py)
            clicks.append({"session_id": ses_id, "click_no": n, "t_ms": int(tt * 1000), "x": px, "y": py,
                           "element_id": f"{screen_id[(scr, ver)]}_{key}" if key else "",
                           "is_correct": int(target is not None)})
        sessions.append({"session_id": ses_id, "tester_id": t["tester_id"], "task_id": task_id,
                         "screen_id": screen_id[(scr, ver)], "version": ver, "date": str(day),
                         "success": int(success), "time_s": round(float(time_s), 1),
                         "clicks": total, "errors": errors, "gave_up": gave_up, "hints_used": hints})
sessions_df = pd.DataFrame(sessions)
clicks_df = pd.DataFrame(clicks)

# ---------- SUS
sus = []
base = {("школьник", "A"): 55, ("школьник", "B"): 73, ("взрослый", "A"): 80, ("взрослый", "B"): 85}
for _, t in testers_df.iterrows():
    u = base[(t["group"], t["version"])] + rng.normal(0, 8)
    a = (u - 50) / 25
    row = {"tester_id": t["tester_id"], "version": t["version"]}
    for q in range(1, 11):
        v = 3 + a if q % 2 == 1 else 3 - a
        row[f"q{q}"] = int(np.clip(round(v + rng.normal(0, 0.7)), 1, 5))
    sus.append(row)
sus_df = pd.DataFrame(sus)

# ---------- UX issues
issues_df = pd.DataFrame([
    ("I01", "editor", "A", "Иконку шестерни путают с мотором", 3, 1, 0, 1.5, 12),
    ("I02", "editor", "A", "Иконки деталей без подписей", 3, 1, 0, 1.0, 8),
    ("I03", "editor", "A", "Кнопка «Испытать» мелкая и в углу", 2, 1, 1, 0.5, 6),
    ("I04", "editor", "A", "«Повернуть» рядом с «Испытать», частые промахи", 2, 1, 0, 0.5, 5),
    ("I05", "blocks", "A", "«Запуск» и «Стоп» одинаковые и рядом", 4, 1, 0, 1.0, 10),
    ("I06", "blocks", "A", "Мелкие категории блоков на телефоне", 3, 1, 0, 2.0, 16),
    ("I07", "blocks", "A", "Не видно, куда перетаскивать блок", 3, 1, 1, 2.5, 20),
    ("I08", "menu", "A", "Гараж спрятан в угол без подписи", 3, 1, 0, 1.0, 7),
    ("I09", "menu", "A", "«Магазин» крупнее «Гаража» и отвлекает", 2, 1, 0, 0.5, 4),
    ("I10", "editor", "B", "Рама на сцене не подсвечивается при наведении детали", 2, 1, 1, 1.5, 10),
    ("I11", "blocks", "B", "Подсказка к блоку «повторять» появляется поздно", 1, 1, 0, 1.0, 6),
    ("I12", "menu", "B", "Миссии без номера сложности", 1, 1, 1, 0.5, 3),
], columns=["issue_id", "screen", "version", "issue", "severity", "found_by_kids", "found_by_adults",
            "fix_hours_on_mockup", "fix_hours_after_code"])

for name, df in [("screens", screens_df), ("elements", elements_df), ("tasks", tasks_df), ("testers", testers_df),
                 ("sessions", sessions_df), ("clicks", clicks_df), ("sus", sus_df), ("ux_issues", issues_df)]:
    df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    print(name, len(df))
