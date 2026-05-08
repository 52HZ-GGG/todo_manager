import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, date

from .constants import DEFAULT_CATEGORIES, DEFAULT_CATEGORIES_ZH
from .settings import get_sections


class TodoDialog(tk.Toplevel):
    """Dialog for adding or editing a todo item."""

    def __init__(self, parent, categories, t, title_key="add_todo", todo=None):
        super().__init__(parent)
        self.t = t
        self.title(t(title_key))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result = None
        self.categories = categories

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        # Title
        ttk.Label(frame, text=t("title_label")).grid(row=0, column=0, sticky="w", pady=4)
        self.title_var = tk.StringVar(value=todo["title"] if todo else "")
        ttk.Entry(frame, textvariable=self.title_var, width=40).grid(row=0, column=1, pady=4, padx=(8, 0))

        # Category
        ttk.Label(frame, text=t("category_label")).grid(row=1, column=0, sticky="w", pady=4)
        self.cat_var = tk.StringVar(value=todo["category"] if todo else categories[0])
        ttk.Combobox(frame, textvariable=self.cat_var, values=categories, state="readonly", width=37).grid(
            row=1, column=1, pady=4, padx=(8, 0)
        )

        # Deadline date
        ttk.Label(frame, text=t("deadline_label")).grid(row=2, column=0, sticky="w", pady=4)
        date_frame = ttk.Frame(frame)
        date_frame.grid(row=2, column=1, sticky="w", pady=4, padx=(8, 0))

        default_date = todo["deadline"] if todo else date.today().isoformat()
        parts = default_date.split("-")

        self.year_var = tk.StringVar(value=parts[0])
        self.month_var = tk.StringVar(value=parts[1])
        self.day_var = tk.StringVar(value=parts[2])

        ttk.Entry(date_frame, textvariable=self.year_var, width=6).pack(side="left")
        ttk.Label(date_frame, text="-").pack(side="left")
        ttk.Entry(date_frame, textvariable=self.month_var, width=4).pack(side="left")
        ttk.Label(date_frame, text="-").pack(side="left")
        ttk.Entry(date_frame, textvariable=self.day_var, width=4).pack(side="left")
        ttk.Label(date_frame, text=t("date_hint")).pack(side="left", padx=(8, 0))

        # Deadline time (optional)
        ttk.Label(frame, text=t("time_label")).grid(row=3, column=0, sticky="w", pady=4)
        time_frame = ttk.Frame(frame)
        time_frame.grid(row=3, column=1, sticky="w", pady=4, padx=(8, 0))

        default_time = todo.get("deadline_time", "") if todo else ""
        tp = default_time.split(":") if default_time and ":" in default_time else ["", ""]
        self.hour_var = tk.StringVar(value=tp[0])
        self.min_var = tk.StringVar(value=tp[1])

        ttk.Entry(time_frame, textvariable=self.hour_var, width=4).pack(side="left")
        ttk.Label(time_frame, text=":").pack(side="left")
        ttk.Entry(time_frame, textvariable=self.min_var, width=4).pack(side="left")
        ttk.Label(time_frame, text=t("time_hint")).pack(side="left", padx=(8, 0))

        # Importance
        ttk.Label(frame, text=t("importance_label")).grid(row=4, column=0, sticky="w", pady=4)
        self.important_var = tk.BooleanVar(value=todo.get("important", True) if todo else True)
        imp_frame = ttk.Frame(frame)
        imp_frame.grid(row=4, column=1, sticky="w", pady=4, padx=(8, 0))
        ttk.Radiobutton(imp_frame, text=t("important"), variable=self.important_var, value=True).pack(side="left")
        ttk.Radiobutton(imp_frame, text=t("not_important"), variable=self.important_var, value=False).pack(side="left", padx=(12, 0))

        # Urgency
        ttk.Label(frame, text=t("urgency_label")).grid(row=5, column=0, sticky="w", pady=4)
        self.urgent_var = tk.BooleanVar(value=todo.get("urgent", True) if todo else True)
        urg_frame = ttk.Frame(frame)
        urg_frame.grid(row=5, column=1, sticky="w", pady=4, padx=(8, 0))
        ttk.Radiobutton(urg_frame, text=t("urgent"), variable=self.urgent_var, value=True).pack(side="left")
        ttk.Radiobutton(urg_frame, text=t("not_urgent"), variable=self.urgent_var, value=False).pack(side="left", padx=(12, 0))

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=(16, 0))
        ttk.Button(btn_frame, text=t("ok"), command=self._on_ok, width=10).pack(side="left", padx=4)
        ttk.Button(btn_frame, text=t("cancel"), command=self.destroy, width=10).pack(side="left", padx=4)

        self.bind("<Return>", lambda e: self._on_ok())
        self.bind("<Escape>", lambda e: self.destroy())

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _on_ok(self):
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning(self.t("warning"), self.t("title_empty"), parent=self)
            return

        y, m, d = self.year_var.get().strip(), self.month_var.get().strip(), self.day_var.get().strip()
        try:
            deadline = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
            datetime.strptime(deadline, "%Y-%m-%d")
        except (ValueError, TypeError):
            messagebox.showwarning(self.t("warning"), self.t("invalid_date"), parent=self)
            return

        h, mi = self.hour_var.get().strip(), self.min_var.get().strip()
        deadline_time = ""
        if h or mi:
            try:
                deadline_time = f"{int(h):02d}:{int(mi):02d}"
                datetime.strptime(deadline_time, "%H:%M")
            except (ValueError, TypeError):
                messagebox.showwarning(self.t("warning"), self.t("invalid_time"), parent=self)
                return

        self.result = {
            "title": title,
            "category": self.cat_var.get(),
            "deadline": deadline,
            "deadline_time": deadline_time,
            "important": self.important_var.get(),
            "urgent": self.urgent_var.get(),
        }
        self.destroy()


class CategoryDialog(tk.Toplevel):
    """Dialog for managing custom categories."""

    def __init__(self, parent, categories, t):
        super().__init__(parent)
        self.t = t
        self.title(t("manage_categories"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.categories = list(categories)
        self.result = None
        self._default_cats = set(DEFAULT_CATEGORIES_ZH if t("language") == "EN" else DEFAULT_CATEGORIES)

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(frame, height=8, width=30)
        self.listbox.grid(row=0, column=0, rowspan=3, padx=(0, 8))
        for c in self.categories:
            self.listbox.insert("end", c)

        ttk.Button(frame, text=t("add"), command=self._add, width=10).grid(row=0, column=1, pady=2)
        ttk.Button(frame, text=t("remove"), command=self._remove, width=10).grid(row=1, column=1, pady=2)
        ttk.Button(frame, text=t("ok"), command=self._on_ok, width=10).grid(row=2, column=1, pady=(16, 2))

        self.bind("<Escape>", lambda e: self.destroy())

        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _add(self):
        name = simpledialog.askstring(self.t("add_category"), self.t("category_name"), parent=self)
        if name and name.strip() and name.strip() not in self.categories:
            self.categories.append(name.strip())
            self.listbox.insert("end", name.strip())

    def _remove(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        cat = self.categories[idx]
        if cat in self._default_cats:
            messagebox.showinfo(self.t("info"), self.t("default_cat_protected").format(cat=cat), parent=self)
            return
        self.categories.pop(idx)
        self.listbox.delete(idx)

    def _on_ok(self):
        self.result = self.categories
        self.destroy()


class SettingsDialog(tk.Toplevel):
    """Dialog for app settings. Iterates over registered setting sections."""

    def __init__(self, parent, t, settings):
        super().__init__(parent)
        self.t = t
        self.title(t("settings"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result = None
        self._settings = dict(settings)

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        self._sections = []
        row = 0
        for section in get_sections():
            row = section.build_ui(frame, row, t, self._settings)
            self._sections.append(section)

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(16, 0))
        ttk.Button(btn_frame, text=t("ok"), command=self._on_ok, width=10).pack(side="left", padx=4)
        ttk.Button(btn_frame, text=t("cancel"), command=self.destroy, width=10).pack(side="left", padx=4)

        self.bind("<Return>", lambda e: self._on_ok())
        self.bind("<Escape>", lambda e: self.destroy())

        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _on_ok(self):
        self.result = {}
        for section in self._sections:
            self.result.update(section.collect())
        self.destroy()
