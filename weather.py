import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request
import json
import threading

API_URL = "https://api.openweathermap.org/data/2.5/weather"

WEATHER_ICONS = {
    "01": "☀️", "02": "⛅", "03": "☁️", "04": "☁️",
    "09": "🌧️", "10": "🌦️", "11": "⛈️", "13": "❄️", "50": "🌫️"
}

BG = "#0f172a"
CARD = "#1e293b"
ACCENT = "#38bdf8"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"
BORDER = "#334155"


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather")
        self.geometry("420x580")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.unit = tk.StringVar(value="metric")
        self._build_ui()

    def _build_ui(self):
        pad = dict(padx=20)

        # ── API key ──────────────────────────────────────────────
        tk.Label(self, text="OpenWeatherMap API Key", bg=BG, fg=MUTED,
                 font=("Helvetica", 10)).pack(anchor="w", pady=(20, 2), **pad)
        self.api_entry = tk.Entry(self, show="•", bg=CARD, fg=TEXT, insertbackground=TEXT,
                                  relief="flat", font=("Helvetica", 11),
                                  highlightthickness=1, highlightbackground=BORDER,
                                  highlightcolor=ACCENT)
        self.api_entry.pack(fill="x", ipady=7, **pad)

        # ── City search ──────────────────────────────────────────
        tk.Label(self, text="City", bg=BG, fg=MUTED,
                 font=("Helvetica", 10)).pack(anchor="w", pady=(14, 2), **pad)

        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", **pad)
        self.city_entry = tk.Entry(row, bg=CARD, fg=TEXT, insertbackground=TEXT,
                                   relief="flat", font=("Helvetica", 11),
                                   highlightthickness=1, highlightbackground=BORDER,
                                   highlightcolor=ACCENT)
        self.city_entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.city_entry.bind("<Return>", lambda e: self._search())

        self.search_btn = tk.Button(row, text="Search", bg=ACCENT, fg="#0f172a",
                                    font=("Helvetica", 10, "bold"), relief="flat",
                                    cursor="hand2", padx=14, command=self._search)
        self.search_btn.pack(side="left", padx=(8, 0), ipady=7)

        # ── Unit toggle ──────────────────────────────────────────
        tog = tk.Frame(self, bg=BG)
        tog.pack(anchor="w", pady=(10, 0), **pad)
        for label, val in (("°C", "metric"), ("°F", "imperial")):
            tk.Radiobutton(tog, text=label, variable=self.unit, value=val,
                           bg=BG, fg=MUTED, selectcolor=BG, activebackground=BG,
                           font=("Helvetica", 10), command=self._on_unit_change
                           ).pack(side="left", padx=(0, 10))

        # ── Status label ─────────────────────────────────────────
        self.status = tk.Label(self, text="", bg=BG, fg="#f87171",
                               font=("Helvetica", 10))
        self.status.pack(pady=(6, 0))

        # ── Result card ──────────────────────────────────────────
        self.card = tk.Frame(self, bg=CARD, bd=0, highlightthickness=1,
                             highlightbackground=BORDER)
        self.card.pack(fill="x", padx=20, pady=(16, 0))
        self.card.pack_forget()

        cpad = dict(padx=20)

        self.lbl_icon = tk.Label(self.card, text="", bg=CARD, font=("Helvetica", 52))
        self.lbl_icon.pack(pady=(20, 0))

        self.lbl_temp = tk.Label(self.card, text="", bg=CARD, fg=TEXT,
                                 font=("Helvetica", 48, "bold"))
        self.lbl_temp.pack()

        self.lbl_desc = tk.Label(self.card, text="", bg=CARD, fg=MUTED,
                                 font=("Helvetica", 13))
        self.lbl_desc.pack()

        self.lbl_city = tk.Label(self.card, text="", bg=CARD, fg=ACCENT,
                                 font=("Helvetica", 14, "bold"))
        self.lbl_city.pack(pady=(2, 16))

        sep = tk.Frame(self.card, bg=BORDER, height=1)
        sep.pack(fill="x", **cpad)

        # stat grid
        stats = tk.Frame(self.card, bg=CARD)
        stats.pack(fill="x", padx=20, pady=16)
        stats.columnconfigure((0, 1), weight=1)

        self.stat_vars = {}
        stat_defs = [
            ("feels_like", "Feels like", 0, 0),
            ("humidity",   "Humidity",   0, 1),
            ("wind",       "Wind",       1, 0),
            ("visibility", "Visibility", 1, 1),
        ]
        for key, label, r, c in stat_defs:
            f = tk.Frame(stats, bg=BORDER, padx=12, pady=10)
            f.grid(row=r, column=c, padx=4, pady=4, sticky="ew")
            tk.Label(f, text=label, bg=BORDER, fg=MUTED,
                     font=("Helvetica", 9)).pack(anchor="w")
            var = tk.StringVar()
            tk.Label(f, textvariable=var, bg=BORDER, fg=TEXT,
                     font=("Helvetica", 14, "bold")).pack(anchor="w")
            self.stat_vars[key] = var

        tk.Label(self.card, text="", bg=CARD, height=1).pack()

        self._last_city = ""

    # ── Helpers ──────────────────────────────────────────────────

    def _on_unit_change(self):
        if self._last_city:
            self._fetch(self._last_city)

    def _search(self):
        city = self.city_entry.get().strip()
        if not city:
            self.status.config(text="Please enter a city name.")
            return
        self._fetch(city)

    def _fetch(self, city):
        key = self.api_entry.get().strip()
        if not key:
            self.status.config(text="Please enter your API key.")
            return
        self.status.config(text="Fetching…", fg=MUTED)
        self.search_btn.config(state="disabled")
        self.card.pack_forget()
        threading.Thread(target=self._do_fetch, args=(city, key), daemon=True).start()

    def _do_fetch(self, city, key):
        unit = self.unit.get()
        url = f"{API_URL}?q={urllib.parse.quote(city)}&units={unit}&appid={key}"
        try:
            with urllib.request.urlopen(url, timeout=8) as r:
                data = json.loads(r.read())
            self.after(0, self._update_ui, data)
        except urllib.error.HTTPError as e:
            body = json.loads(e.read())
            self.after(0, self._show_error, body.get("message", "Error."))
        except Exception as ex:
            self.after(0, self._show_error, str(ex))

    def _update_ui(self, d):
        import urllib.parse  # noqa
        unit = self.unit.get()
        unit_sym = "°C" if unit == "metric" else "°F"
        wind_unit = "m/s" if unit == "metric" else "mph"

        icon_code = d["weather"][0]["icon"][:2]
        icon = WEATHER_ICONS.get(icon_code, "🌡️")
        temp = round(d["main"]["temp"])
        feels = round(d["main"]["feels_like"])
        desc = d["weather"][0]["description"].capitalize()
        city_name = f"{d['name']}, {d['sys']['country']}"
        humidity = d["main"]["humidity"]
        wind = round(d["wind"]["speed"])
        vis = d.get("visibility", 0)
        vis_str = f"{vis/1000:.1f} km" if vis >= 1000 else f"{vis} m"

        self.lbl_icon.config(text=icon)
        self.lbl_temp.config(text=f"{temp}{unit_sym}")
        self.lbl_desc.config(text=desc)
        self.lbl_city.config(text=city_name)
        self.stat_vars["feels_like"].set(f"{feels}{unit_sym}")
        self.stat_vars["humidity"].set(f"{humidity}%")
        self.stat_vars["wind"].set(f"{wind} {wind_unit}")
        self.stat_vars["visibility"].set(vis_str)

        self._last_city = d["name"]
        self.status.config(text="")
        self.search_btn.config(state="normal")
        self.card.pack(fill="x", padx=20, pady=(16, 20))

    def _show_error(self, msg):
        self.status.config(text=msg.capitalize(), fg="#f87171")
        self.search_btn.config(state="normal")


import urllib.parse  # ensure available at module level

if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()
