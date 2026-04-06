import json
import os
import sys
import platform
import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass, asdict
from datetime import datetime, date
import textwrap

if platform.system() == "Windows":
    try:
        import winsound
    except Exception:
        winsound = None
else:
    winsound = None

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(APP_DIR, "christian_discernment_alarm_data.json")
LOG_PATH = os.path.join(APP_DIR, "christian_discernment_alarm_log.txt")

VERSES = [
    ("Matthew 6:33", "Seek first the kingdom of God and his righteousness, and all these things will be added to you."),
    ("Psalm 119:105", "Your word is a lamp to my feet and a light to my path."),
    ("Galatians 6:9", "Let us not grow weary of doing good, for in due season we will reap, if we do not give up."),
    ("Philippians 4:6-7", "Do not be anxious about anything ... and the peace of God, which surpasses all understanding, will guard your hearts and your minds in Christ Jesus."),
    ("2 Corinthians 12:9", "My grace is sufficient for you, for my power is made perfect in weakness."),
    ("Micah 6:8", "What does the Lord require of you but to do justice, and to love kindness, and to walk humbly with your God?"),
    ("Joshua 1:9", "Be strong and courageous. Do not be frightened, and do not be dismayed, for the Lord your God is with you wherever you go."),
    ("Romans 12:12", "Rejoice in hope, be patient in tribulation, be constant in prayer."),
]

PRAYERS = {
    "Morning": "Lord, order my thoughts, guard my heart, and help me do the next faithful thing today.",
    "Midday": "Lord, steady me again. Help me return to truth, not escape.",
    "Evening": "Lord, thank you for today. Show me what to confess, what to learn, and how to walk better tomorrow.",
}

BAD_MOOD_PROTOCOL = [
    "Read today’s verse once out loud.",
    "Pray one honest sentence to God.",
    "Drink water and stand up for one minute.",
    "Choose one non-negotiable or one reduced task.",
    "Work for 10 minutes only, then reassess.",
    "Avoid obvious escape spirals: doomscrolling, rage replies, lust, bingeing, hiding.",
]

NON_NEGOTIABLE_EXAMPLES = [
    "Brief prayer",
    "Read one Bible verse or short passage",
    "Eat / drink water / take medicine",
    "Attend class / essential work / urgent reply",
    "Keep a promise due today",
    "Basic hygiene",
]

@dataclass
class TaskDecision:
    task: str
    category: str
    reason: str
    minimum_version: str
    created_at: str


class ChristianDiscernmentEngine:
    @staticmethod
    def decide(task: str, *, spiritual: bool, health: bool, due_today: bool,
               promise: bool, can_shrink: bool, optional: bool,
               tomorrow_harm: bool) -> TaskDecision:
        task_clean = task.strip()
        now = datetime.now().isoformat(timespec="seconds")

        if not task_clean:
            return TaskDecision(
                task="",
                category="Need more detail",
                reason="Enter a concrete task first.",
                minimum_version="Write the task in one clear sentence.",
                created_at=now,
            )

        reasons = []

        if spiritual:
            reasons.append("This supports your duty to God and should not disappear on a low-mood day.")
        if health:
            reasons.append("This stabilizes your body or mind, so delay can make the next day worse.")
        if due_today:
            reasons.append("This is time-sensitive today.")
        if promise:
            reasons.append("This affects a commitment you have already made.")
        if tomorrow_harm:
            reasons.append("Postponing is likely to create avoidable trouble tomorrow.")

        high_priority = spiritual or health or due_today or promise or tomorrow_harm

        if high_priority and not can_shrink:
            return TaskDecision(
                task=task_clean,
                category="Must do today",
                reason=" ".join(reasons) if reasons else "This is a core duty or urgent responsibility.",
                minimum_version="Do the task now or start immediately with the first concrete step.",
                created_at=now,
            )

        if high_priority and can_shrink:
            return TaskDecision(
                task=task_clean,
                category="Do a reduced version today",
                reason=(" ".join(reasons) + " The full version may be too heavy, but fully skipping it would be unwise.").strip(),
                minimum_version=ChristianDiscernmentEngine.suggest_minimum(task_clean),
                created_at=now,
            )

        if optional and not tomorrow_harm and not due_today and not promise:
            return TaskDecision(
                task=task_clean,
                category="Can postpone to tomorrow",
                reason="This looks helpful but non-urgent. Delaying it one day should not cause real harm.",
                minimum_version="Schedule a clear time for tomorrow so postponing does not become avoidance.",
                created_at=now,
            )

        if can_shrink:
            return TaskDecision(
                task=task_clean,
                category="Do a reduced version today",
                reason="This is not fully urgent, but keeping the chain alive today is wiser than dropping it entirely.",
                minimum_version=ChristianDiscernmentEngine.suggest_minimum(task_clean),
                created_at=now,
            )

        return TaskDecision(
            task=task_clean,
            category="Can postpone to tomorrow",
            reason="This does not appear urgent, morally weighty, or harmful to move by one day.",
            minimum_version="Put it into tomorrow’s plan with a real timeslot.",
            created_at=now,
        )

    @staticmethod
    def suggest_minimum(task: str) -> str:
        lower = task.lower()
        if "study" in lower or "revision" in lower or "read" in lower:
            return "Do 10 focused minutes only, then reassess."
        if "reply" in lower or "email" in lower or "message" in lower:
            return "Send one honest, concise reply now."
        if "clean" in lower or "tidy" in lower:
            return "Clear one small area only, such as your desk."
        if "pray" in lower:
            return "Pray one honest sentence to God right now."
        if "bible" in lower or "verse" in lower or "scripture" in lower:
            return "Read one verse or one short paragraph only."
        if "exercise" in lower or "workout" in lower or "walk" in lower:
            return "Do 5-10 minutes of light movement only."
        return "Work on the first 10-minute version of this task only."


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Christian Discernment Alarm")
        self.geometry("1080x760")
        self.minsize(960, 680)
        self.configure(bg="#f5f5f5")

        self.data = self.load_data()
        self.today_str = date.today().isoformat()
        self.daily_plan = self.data.setdefault("plans", {}).setdefault(self.today_str, {
            "must_do": [],
            "reduced": [],
            "postpone": [],
            "intention": "",
            "reflection": "",
        })

        self.timer_running = False
        self.timer_job = None
        self.timer_seconds_left = 25 * 60

        self.mood_var = tk.StringVar(value="Okay")
        self.timer_min_var = tk.StringVar(value="25")
        self.status_var = tk.StringVar(value="Ready. Seek faithfulness, not perfection.")
        self.daily_intention_var = tk.StringVar(value=self.daily_plan.get("intention", ""))
        self.keep_topmost_var = tk.BooleanVar(value=self.data.get("always_on_top", False))

        self.task_text_var = tk.StringVar()
        self.spiritual_var = tk.BooleanVar(value=False)
        self.health_var = tk.BooleanVar(value=False)
        self.due_today_var = tk.BooleanVar(value=False)
        self.promise_var = tk.BooleanVar(value=False)
        self.can_shrink_var = tk.BooleanVar(value=True)
        self.optional_var = tk.BooleanVar(value=False)
        self.tomorrow_harm_var = tk.BooleanVar(value=False)

        self.verse_ref, self.verse_text = self.pick_daily_verse()

        self.build_ui()
        self.refresh_plan_lists()
        self.refresh_log_view()
        self.apply_topmost_setting()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_ui(self):
        outer = ttk.Frame(self, padding=12)
        outer.pack(fill="both", expand=True)

        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="Christian Discernment Alarm", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Checkbutton(top, text="Always on top", variable=self.keep_topmost_var,
                        command=self.apply_topmost_setting).pack(side="right")

        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)

        self.dashboard_tab = ttk.Frame(notebook, padding=10)
        self.discernment_tab = ttk.Frame(notebook, padding=10)
        self.log_tab = ttk.Frame(notebook, padding=10)

        notebook.add(self.dashboard_tab, text="Dashboard")
        notebook.add(self.discernment_tab, text="Discernment")
        notebook.add(self.log_tab, text="Logs & Reflection")

        self.build_dashboard_tab()
        self.build_discernment_tab()
        self.build_log_tab()

        bottom = ttk.Label(outer, textvariable=self.status_var, anchor="w")
        bottom.pack(fill="x", pady=(8, 0))

    def build_dashboard_tab(self):
        left = ttk.Frame(self.dashboard_tab)
        right = ttk.Frame(self.dashboard_tab)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))

        verse_frame = ttk.LabelFrame(left, text="Today’s verse", padding=10)
        verse_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(verse_frame, text=self.verse_ref, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(verse_frame, text=textwrap.fill(self.verse_text, width=70), justify="left", wraplength=520).pack(anchor="w", pady=(6, 0))

        prayer_frame = ttk.LabelFrame(left, text="Prayer prompts", padding=10)
        prayer_frame.pack(fill="x", pady=(0, 10))
        for label, text in PRAYERS.items():
            ttk.Label(prayer_frame, text=f"{label}:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
            ttk.Label(prayer_frame, text=textwrap.fill(text, width=70), wraplength=520, justify="left").pack(anchor="w", pady=(0, 6))

        intention_frame = ttk.LabelFrame(left, text="Daily intention", padding=10)
        intention_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(intention_frame, text="One faithful thing you must not abandon today:").pack(anchor="w")
        ttk.Entry(intention_frame, textvariable=self.daily_intention_var).pack(fill="x", pady=(6, 6))
        ttk.Button(intention_frame, text="Save intention", command=self.save_intention).pack(anchor="w")

        timer_frame = ttk.LabelFrame(left, text="Focus timer", padding=10)
        timer_frame.pack(fill="x")
        timer_top = ttk.Frame(timer_frame)
        timer_top.pack(fill="x")
        ttk.Label(timer_top, text="Minutes:").pack(side="left")
        ttk.Entry(timer_top, textvariable=self.timer_min_var, width=8).pack(side="left", padx=(6, 12))
        ttk.Label(timer_top, text="Mood:").pack(side="left")
        ttk.Combobox(timer_top, textvariable=self.mood_var,
                     values=["Strong", "Okay", "Low", "Overwhelmed"], state="readonly", width=14).pack(side="left", padx=(6, 0))

        self.timer_label = ttk.Label(timer_frame, text=self.format_seconds(self.timer_seconds_left), font=("Consolas", 26, "bold"))
        self.timer_label.pack(pady=10)

        timer_buttons = ttk.Frame(timer_frame)
        timer_buttons.pack(fill="x")
        ttk.Button(timer_buttons, text="Start", command=self.start_timer).pack(side="left", padx=(0, 6))
        ttk.Button(timer_buttons, text="Pause", command=self.pause_timer).pack(side="left", padx=6)
        ttk.Button(timer_buttons, text="Reset", command=self.reset_timer).pack(side="left", padx=6)
        ttk.Button(timer_buttons, text="Test alarm", command=lambda: self.play_alarm(soft=False)).pack(side="left", padx=6)
        ttk.Button(timer_buttons, text="Faithful minimum mode", command=self.show_bad_mood_protocol).pack(side="left", padx=6)

        plan_frame = ttk.LabelFrame(right, text="Today’s plan", padding=10)
        plan_frame.pack(fill="both", expand=True, pady=(0, 10))

        columns_frame = ttk.Frame(plan_frame)
        columns_frame.pack(fill="both", expand=True)

        self.must_list = self.make_plan_list(columns_frame, "Must do today")
        self.reduced_list = self.make_plan_list(columns_frame, "Reduced version today")
        self.postpone_list = self.make_plan_list(columns_frame, "Can postpone")

        support_frame = ttk.LabelFrame(right, text="Bad-mood Christian fallback", padding=10)
        support_frame.pack(fill="both", expand=True)
        ttk.Label(support_frame, text="When low, do not disappear from God or duty.", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.bad_mood_text = tk.Text(support_frame, height=11, wrap="word")
        self.bad_mood_text.pack(fill="both", expand=True, pady=(8, 0))
        self.bad_mood_text.insert("1.0", self.get_bad_mood_protocol_text())
        self.bad_mood_text.config(state="disabled")

    def make_plan_list(self, parent, title):
        frame = ttk.Frame(parent)
        frame.pack(side="left", fill="both", expand=True, padx=4)
        ttk.Label(frame, text=title, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        listbox = tk.Listbox(frame, height=18)
        listbox.pack(fill="both", expand=True, pady=(6, 0))
        return listbox

    def build_discernment_tab(self):
        container = ttk.Frame(self.discernment_tab)
        container.pack(fill="both", expand=True)

        form = ttk.LabelFrame(container, text="Should I do this today or postpone it?", padding=10)
        form.pack(fill="x")

        ttk.Label(form, text="Task").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.task_text_var, width=70).grid(row=0, column=1, columnspan=3, sticky="ew", padx=(6, 0), pady=(0, 8))

        ttk.Checkbutton(form, text="Duty to God / spiritual baseline", variable=self.spiritual_var).grid(row=1, column=0, sticky="w", pady=2)
        ttk.Checkbutton(form, text="Health / stability baseline", variable=self.health_var).grid(row=1, column=1, sticky="w", pady=2)
        ttk.Checkbutton(form, text="Due today", variable=self.due_today_var).grid(row=1, column=2, sticky="w", pady=2)
        ttk.Checkbutton(form, text="Promise to someone", variable=self.promise_var).grid(row=1, column=3, sticky="w", pady=2)

        ttk.Checkbutton(form, text="Can be reduced instead of skipped", variable=self.can_shrink_var).grid(row=2, column=0, sticky="w", pady=2)
        ttk.Checkbutton(form, text="Optional / perfectionist / extra", variable=self.optional_var).grid(row=2, column=1, sticky="w", pady=2)
        ttk.Checkbutton(form, text="Postponing likely causes trouble tomorrow", variable=self.tomorrow_harm_var).grid(row=2, column=2, columnspan=2, sticky="w", pady=2)

        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=0, columnspan=4, sticky="w", pady=(10, 0))
        ttk.Button(buttons, text="Explain decision", command=self.analyze_task).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Clear", command=self.clear_task_form).pack(side="left")

        form.columnconfigure(1, weight=1)
        form.columnconfigure(2, weight=1)
        form.columnconfigure(3, weight=1)

        output = ttk.LabelFrame(container, text="Reasoning", padding=10)
        output.pack(fill="both", expand=True, pady=(10, 0))

        self.decision_text = tk.Text(output, wrap="word")
        self.decision_text.pack(fill="both", expand=True)
        starter = (
            "The app decides by duty, harm, promises, and whether the task can be shrunk.\n\n"
            "Use this when you are unsure whether postponing is wisdom or avoidance."
        )
        self.decision_text.insert("1.0", starter)

    def build_log_tab(self):
        top = ttk.Frame(self.log_tab)
        top.pack(fill="x", pady=(0, 10))
        ttk.Button(top, text="Refresh log", command=self.refresh_log_view).pack(side="left")
        ttk.Button(top, text="Save evening reflection", command=self.save_reflection).pack(side="left", padx=6)

        reflection_frame = ttk.LabelFrame(self.log_tab, text="Evening reflection", padding=10)
        reflection_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(reflection_frame, text="What grace did God give today? What needs confession? What will you do tomorrow?").pack(anchor="w")
        self.reflection_box = tk.Text(reflection_frame, height=6, wrap="word")
        self.reflection_box.pack(fill="x", pady=(8, 0))
        existing = self.daily_plan.get("reflection", "")
        if existing:
            self.reflection_box.insert("1.0", existing)

        history_frame = ttk.LabelFrame(self.log_tab, text="Session log", padding=10)
        history_frame.pack(fill="both", expand=True)
        self.log_text = tk.Text(history_frame, wrap="word")
        self.log_text.pack(fill="both", expand=True)

    def pick_daily_verse(self):
        day_index = date.today().toordinal() % len(VERSES)
        return VERSES[day_index]

    def apply_topmost_setting(self):
        self.attributes("-topmost", self.keep_topmost_var.get())
        self.data["always_on_top"] = self.keep_topmost_var.get()
        self.save_data()

    def save_intention(self):
        text = self.daily_intention_var.get().strip()
        self.daily_plan["intention"] = text
        self.save_data()
        self.append_log(f"Saved daily intention: {text}")
        self.status_var.set("Daily intention saved.")

    def start_timer(self):
        if not self.timer_running:
            if self.timer_seconds_left <= 0:
                self.reset_timer()
            self.timer_running = True
            self.tick()
            self.status_var.set("Timer running.")

    def pause_timer(self):
        self.timer_running = False
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.status_var.set("Timer paused.")

    def reset_timer(self):
        self.pause_timer()
        try:
            minutes = max(1, int(self.timer_min_var.get()))
        except ValueError:
            minutes = 25
            self.timer_min_var.set("25")
        self.timer_seconds_left = minutes * 60
        self.timer_label.config(text=self.format_seconds(self.timer_seconds_left))
        self.status_var.set("Timer reset.")

    def tick(self):
        if not self.timer_running:
            return
        self.timer_label.config(text=self.format_seconds(self.timer_seconds_left))
        if self.timer_seconds_left <= 0:
            self.timer_running = False
            self.on_timer_complete()
            return
        self.timer_seconds_left -= 1
        self.timer_job = self.after(1000, self.tick)

    def on_timer_complete(self):
        self.play_alarm(soft=self.mood_var.get() in {"Low", "Overwhelmed"})
        prompt = self.build_break_prompt()
        self.append_log(f"Timer complete. Break prompt shown. Mood: {self.mood_var.get()}")
        self.status_var.set("Timer complete.")
        messagebox.showinfo("Break prompt", prompt)
        self.reset_timer()

    def play_alarm(self, soft=False):
        if winsound:
            if soft:
                sequence = [(880, 130), (660, 130), (880, 180)]
            else:
                sequence = [(1046, 180), (1318, 180), (1568, 280)]
            for freq, dur in sequence:
                winsound.Beep(freq, dur)
        else:
            self.bell()

    def build_break_prompt(self):
        base = [
            f"Today’s verse: {self.verse_ref} — {self.verse_text}",
            "Pause. Breathe. Return to truth, not escape.",
        ]
        mood = self.mood_var.get()
        if mood in {"Low", "Overwhelmed"}:
            base.extend(BAD_MOOD_PROTOCOL[:4])
        else:
            base.extend([
                "Pray one short sentence.",
                "Choose the next faithful step.",
                "Restart with one concrete action.",
            ])
        return "\n\n".join(base)

    def get_bad_mood_protocol_text(self):
        lines = [f"{idx}. {item}" for idx, item in enumerate(BAD_MOOD_PROTOCOL, start=1)]
        return "\n".join(lines)

    def show_bad_mood_protocol(self):
        messagebox.showinfo("Faithful minimum mode", self.get_bad_mood_protocol_text())
        self.status_var.set("Faithful minimum mode opened.")

    def analyze_task(self):
        decision = ChristianDiscernmentEngine.decide(
            self.task_text_var.get(),
            spiritual=self.spiritual_var.get(),
            health=self.health_var.get(),
            due_today=self.due_today_var.get(),
            promise=self.promise_var.get(),
            can_shrink=self.can_shrink_var.get(),
            optional=self.optional_var.get(),
            tomorrow_harm=self.tomorrow_harm_var.get(),
        )
        output = (
            f"Task: {decision.task}\n"
            f"Decision: {decision.category}\n\n"
            f"Why:\n{decision.reason}\n\n"
            f"Minimum faithful version:\n{decision.minimum_version}\n"
        )
        self.decision_text.delete("1.0", "end")
        self.decision_text.insert("1.0", output)

        if decision.task:
            self.route_decision_to_plan(decision)
            self.append_log(f"Decision for '{decision.task}': {decision.category}. Reason: {decision.reason}")
            self.status_var.set(f"Decision made: {decision.category}")

    def route_decision_to_plan(self, decision: TaskDecision):
        item = f"{decision.task} — {decision.minimum_version}"
        must_do = self.daily_plan["must_do"]
        reduced = self.daily_plan["reduced"]
        postpone = self.daily_plan["postpone"]

        for bucket in (must_do, reduced, postpone):
            bucket[:] = [x for x in bucket if not x.startswith(decision.task + " —")]

        if decision.category == "Must do today":
            must_do.append(item)
        elif decision.category == "Do a reduced version today":
            reduced.append(item)
        elif decision.category == "Can postpone to tomorrow":
            postpone.append(item)

        self.save_data()
        self.refresh_plan_lists()

    def refresh_plan_lists(self):
        mappings = [
            (self.must_list, self.daily_plan.get("must_do", [])),
            (self.reduced_list, self.daily_plan.get("reduced", [])),
            (self.postpone_list, self.daily_plan.get("postpone", [])),
        ]
        for listbox, items in mappings:
            listbox.delete(0, "end")
            for item in items:
                listbox.insert("end", item)

    def clear_task_form(self):
        self.task_text_var.set("")
        self.spiritual_var.set(False)
        self.health_var.set(False)
        self.due_today_var.set(False)
        self.promise_var.set(False)
        self.can_shrink_var.set(True)
        self.optional_var.set(False)
        self.tomorrow_harm_var.set(False)
        self.status_var.set("Task form cleared.")

    def save_reflection(self):
        text = self.reflection_box.get("1.0", "end").strip()
        self.daily_plan["reflection"] = text
        self.save_data()
        self.append_log(f"Saved evening reflection: {text}")
        self.status_var.set("Evening reflection saved.")

    def append_log(self, line: str):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{stamp}] {line}\n"
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(entry)
        self.refresh_log_view()

    def refresh_log_view(self):
        self.log_text.delete("1.0", "end")
        if os.path.exists(LOG_PATH):
            with open(LOG_PATH, "r", encoding="utf-8") as f:
                self.log_text.insert("1.0", f.read())
        else:
            self.log_text.insert("1.0", "No log entries yet.")

    def load_data(self):
        if os.path.exists(DATA_PATH):
            try:
                with open(DATA_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def save_data(self):
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def on_close(self):
        self.save_intention()
        self.save_reflection()
        self.pause_timer()
        self.save_data()
        self.destroy()

    @staticmethod
    def format_seconds(total):
        mins = total // 60
        secs = total % 60
        return f"{mins:02d}:{secs:02d}"


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
