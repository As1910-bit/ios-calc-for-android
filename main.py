import flet as ft
import math
import struct
import wave
import tempfile
import os
import sys

try:
    import winsound
except ImportError:
    winsound = None

def make_soft_wav(name, freq=380, duration_ms=14, volume=0.14):
    path = os.path.join(tempfile.gettempdir(), f"ios_calc_{name}.wav")
    sample_rate = 44100
    n_samples = int(sample_rate * duration_ms / 1000)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            envelope = math.exp(-i / (n_samples * 0.28))
            sample = int(32767 * volume * envelope * math.sin(2 * math.pi * freq * t))
            frames += struct.pack("<h", sample)
        wf.writeframes(frames)
    return path

SOUND_FILES = {
    "num": make_soft_wav("num", freq=340, duration_ms=12, volume=0.14),
    "op":  make_soft_wav("op",  freq=460, duration_ms=15, volume=0.16),
    "sys": make_soft_wav("sys", freq=260, duration_ms=16, volume=0.14),
}

TRANSLATIONS = {
    "RU": {
        "title": "Калькулятор", "settings": "Настройки", "lang": "Язык интерфейса",
        "theme": "Тема оформления", "angles": "Единицы углов", "round": "Точность округления",
        "sound": "Звук нажатий", "history": "История вычислений", "clear": "Очистить",
        "empty": "История пуста", "close": "Готово", "error": "Ошибка"
    },
    "UK": {
        "title": "Калькулятор", "settings": "Налаштування", "lang": "Мова інтерфейсу",
        "theme": "Тема оформлення", "angles": "Одиниці кутів", "round": "Точність округлення",
        "sound": "Звук натискань", "history": "Історія обчислень", "clear": "Очистити",
        "empty": "Історія порожня", "close": "Готово", "error": "Помилка"
    },
    "EN": {
        "title": "Calculator", "settings": "Settings", "lang": "Language",
        "theme": "Appearance", "angles": "Angle Unit", "round": "Decimal Places",
        "sound": "Click Sound", "history": "History", "clear": "Clear",
        "empty": "No History", "close": "Done", "error": "Error"
    }
}

def main(page: ft.Page):
    page.title = "iOS Calculator"
    page.padding = 16
    page.window.width = 390
    page.window.height = 820

    state = {
        "expr": "", "sci": False, "lang": "RU", "theme": "dark",
        "angle": "DEG", "round": 8, "sound": True, "history": []
    }

    def play_click(kind="num"):
        if state["sound"] and winsound and sys.platform == "win32":
            winsound.PlaySound(SOUND_FILES[kind], winsound.SND_FILENAME | winsound.SND_ASYNC)

    def t(key):
        return TRANSLATIONS[state["lang"]][key]

    def get_colors():
        if state["theme"] == "dark":
            return {
                "bg": "#000000", "fg": "#FFFFFF", "sub": "#8E8E93",
                "num": "#333333", "top": "#A5A5A5", "op": "#FF9F0A",
                "sci": "#1C1C1E", "top_fg": "#000000", "sheet": "#1C1C1E"
            }
        return {
            "bg": "#F2F2F7", "fg": "#000000", "sub": "#636366",
            "num": "#FFFFFF", "top": "#D1D1D6", "op": "#FF9500",
            "sci": "#E5E5EA", "top_fg": "#000000", "sheet": "#FFFFFF"
        }
    sub_display = ft.Text("", size=20, text_align=ft.TextAlign.RIGHT)
    main_display = ft.Text("0", size=54, weight=ft.FontWeight.W_300, text_align=ft.TextAlign.RIGHT, max_lines=1)
    angle_badge = ft.Text("DEG", size=13, weight=ft.FontWeight.BOLD)
    buttons_col = ft.Column(spacing=10, expand=True)

    def eval_expr(raw):
        return eval(raw.replace("×", "*").replace("÷", "/").replace("%", "/100"))

    def format_num(val):
        return str(int(val)) if val == int(val) else str(round(val, state["round"]))

    def run_instant(func, label):
        try:
            raw = state["expr"] or "0"
            res = format_num(func(float(eval_expr(raw))))
            state["history"].append(f"{label}({raw}) = {res}")
            sub_display.value = f"{label}({raw})"
            state["expr"] = res
            main_display.value = res
        except Exception:
            main_display.value = t("error")
            state["expr"] = ""
        page.update()

    def on_btn(char):
        if char in ("+", "-", "×", "÷", "="):
            play_click("op")
        elif char in ("AC", "⌫", "⇄"):
            play_click("sys")
        else:
            play_click("num")

        if char == "⇄":
            state["sci"] = not state["sci"]
            rebuild_ui()
            return
        if char == "AC":
            state["expr"] = ""
            sub_display.value = ""
            main_display.value = "0"
        elif char == "⌫":
            state["expr"] = state["expr"][:-1]
            main_display.value = state["expr"].replace("**", "^") or "0"
        elif char == "=":
            if not state["expr"]:
                return
            try:
                pretty = state["expr"].replace("**", "^")
                res = format_num(eval_expr(state["expr"]))
                state["history"].append(f"{pretty} = {res}")
                sub_display.value = pretty
                state["expr"] = res
                main_display.value = res
            except Exception:
                main_display.value = t("error")
                state["expr"] = ""
        elif char == "(-)":
            state["expr"] = state["expr"][1:] if state["expr"].startswith("-") else ("-" + state["expr"] if state["expr"] else "-")
            main_display.value = state["expr"]
        elif char == "√x":
            run_instant(math.sqrt, "√"); return
        elif char == "∛x":
            run_instant(lambda x: x ** (1/3), "∛"); return
        elif char == "x²":
            run_instant(lambda x: x ** 2, "sqr"); return
        elif char == "1/x":
            run_instant(lambda x: 1 / x, "1/"); return
        elif char == "x!":
            run_instant(lambda x: math.factorial(int(x)), "fact"); return
        elif char in ("sin", "cos", "tan"):
            run_instant(lambda x: getattr(math, char)(math.radians(x) if state["angle"] == "DEG" else x), char); return
        elif char == "ln":
            run_instant(math.log, "ln"); return
        elif char == "π":
            state["expr"] += str(round(math.pi, state["round"]))
            main_display.value = state["expr"]
        elif char == "e":
            state["expr"] += str(round(math.e, state["round"]))
            main_display.value = state["expr"]
        elif char == "xʸ":
            state["expr"] += "**"
            main_display.value = state["expr"].replace("**", "^")
        else:
            state["expr"] += char
            main_display.value = state["expr"].replace("**", "^")
        page.update()
    def open_settings(e):
        play_click("sys")
        c = get_colors()
        def on_lang(ev):
            state["lang"] = list(ev.control.selected)[0]
            page.pop_dialog()
            rebuild_ui()
        def on_theme(ev):
            state["theme"] = list(ev.control.selected)[0]
            page.pop_dialog()
            rebuild_ui()
        def on_angle(ev):
            state["angle"] = list(ev.control.selected)[0]
            angle_badge.value = state["angle"]
            page.update()
        def on_sound(ev):
            state["sound"] = ev.control.value
            if state["sound"]:
                play_click("op")
        def on_round(ev):
            state["round"] = int(ev.control.value)

        dlg = ft.AlertDialog(
            bgcolor=c["sheet"],
            title=ft.Text(t("settings"), color=c["fg"], weight=ft.FontWeight.BOLD),
            content=ft.Column([
                ft.Text(t("lang"), color=c["sub"], size=13),
                ft.SegmentedButton(selected=[state["lang"]], on_change=on_lang, segments=[
                    ft.Segment(value="RU", label=ft.Text("RU")),
                    ft.Segment(value="UK", label=ft.Text("UK")),
                    ft.Segment(value="EN", label=ft.Text("EN")),
                ]),
                ft.Text(t("theme"), color=c["sub"], size=13),
                ft.SegmentedButton(selected=[state["theme"]], on_change=on_theme, segments=[
                    ft.Segment(value="dark", label=ft.Text("Dark")),
                    ft.Segment(value="light", label=ft.Text("Light")),
                ]),
                ft.Text(t("angles"), color=c["sub"], size=13),
                ft.SegmentedButton(selected=[state["angle"]], on_change=on_angle, segments=[
                    ft.Segment(value="DEG", label=ft.Text("DEG")),
                    ft.Segment(value="RAD", label=ft.Text("RAD")),
                ]),
                ft.Row([
                    ft.Text(t("sound"), color=c["fg"], size=14),
                    ft.Switch(value=state["sound"], active_color=c["op"], on_change=on_sound)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(t("round"), color=c["sub"], size=13),
                ft.Slider(min=2, max=12, divisions=10, value=state["round"], label="{value}", on_change=on_round),
            ], tight=True, spacing=8),
            actions=[ft.TextButton(t("close"), on_click=lambda _: page.pop_dialog())]
        )
        page.show_dialog(dlg)

    def open_history(e):
        play_click("sys")
        c = get_colors()
        items = ft.ListView(spacing=8, height=260, width=300)
        if not state["history"]:
            items.controls.append(ft.Text(t("empty"), color=c["sub"], text_align=ft.TextAlign.CENTER))
        else:
            for rec in reversed(state["history"]):
                def pick(ev, r=rec):
                    res = r.split(" = ")[-1]
                    state["expr"] = res
                    main_display.value = res
                    page.pop_dialog()
                    page.update()
                items.controls.append(ft.TextButton(content=ft.Text(rec, color=c["fg"], size=16), on_click=pick))

        dlg = ft.AlertDialog(
            bgcolor=c["sheet"],
            title=ft.Text(t("history"), color=c["fg"], weight=ft.FontWeight.BOLD),
            content=items,
            actions=[
                ft.TextButton(t("clear"), on_click=lambda _: [state["history"].clear(), page.pop_dialog()]),
                ft.TextButton(t("close"), on_click=lambda _: page.pop_dialog())
            ]
        )
        page.show_dialog(dlg)
    def make_btn(text, bg, fg):
        return ft.Container(
            content=ft.Text(text, color=fg, size=18 if state["sci"] else 26, weight=ft.FontWeight.W_500),
            bgcolor=bg, border_radius=100, alignment=ft.Alignment.CENTER,
            expand=True, ink=True, on_click=lambda _, ch=text: on_btn(ch)
        )

    def rebuild_ui():
        c = get_colors()
        page.bgcolor = c["bg"]
        page.title = t("title")
        sub_display.color = c["sub"]
        main_display.color = c["fg"]
        angle_badge.color = c["op"]
        angle_badge.value = state["angle"]

        basic = [
            [("AC", c["top"], c["top_fg"]), ("(-)", c["top"], c["top_fg"]), ("%", c["top"], c["top_fg"]), ("÷", c["op"], "#FFFFFF")],
            [("7", c["num"], c["fg"]), ("8", c["num"], c["fg"]), ("9", c["num"], c["fg"]), ("×", c["op"], "#FFFFFF")],
            [("4", c["num"], c["fg"]), ("5", c["num"], c["fg"]), ("6", c["num"], c["fg"]), ("-", c["op"], "#FFFFFF")],
            [("1", c["num"], c["fg"]), ("2", c["num"], c["fg"]), ("3", c["num"], c["fg"]), ("+", c["op"], "#FFFFFF")],
            [("⇄", c["num"], c["op"]), ("0", c["num"], c["fg"]), (".", c["num"], c["fg"]), ("=", c["op"], "#FFFFFF")]
        ]
        sci = [
            [("(", c["sci"], c["fg"]), (")", c["sci"], c["fg"]), ("x²", c["sci"], c["fg"])],
            [("√x", c["sci"], c["fg"]), ("∛x", c["sci"], c["fg"]), ("xʸ", c["sci"], c["fg"])],
            [("sin", c["sci"], c["fg"]), ("cos", c["sci"], c["fg"]), ("tan", c["sci"], c["fg"])],
            [("ln", c["sci"], c["fg"]), ("π", c["sci"], c["fg"]), ("e", c["sci"], c["fg"])],
            [("1/x", c["sci"], c["fg"]), ("x!", c["sci"], c["fg"]), ("⌫", c["sci"], c["fg"])]
        ]

        buttons_col.controls.clear()
        for r in range(5):
            row_btns = [make_btn(text, bg, fg) for text, bg, fg in (sci[r] if state["sci"] else []) + basic[r]]
            buttons_col.controls.append(ft.Row(row_btns, spacing=10, expand=True))

        page.controls.clear()
        top_bar = ft.Row([
            ft.Row([
                ft.IconButton(ft.Icons.SETTINGS, icon_color=c["op"], on_click=open_settings),
                ft.IconButton(ft.Icons.HISTORY, icon_color=c["op"], on_click=open_history),
            ]),
            angle_badge
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

        display_box = ft.Container(
            content=ft.Column([sub_display, main_display], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=2),
            padding=ft.Padding.only(right=10, bottom=10), alignment=ft.Alignment.BOTTOM_RIGHT
        )
        page.add(top_bar, display_box, buttons_col)
        page.update()

    rebuild_ui()

ft.run(main)


