import uuid
import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
from datetime import datetime, date

from .constants import FONT_SIZE_MAP
from .i18n import get_translator, TRANSLATIONS, get_quadrant_key
from .data import load_todos, save_todos, load_categories, save_categories, load_settings, save_settings, load_score, save_score, get_rank
from .settings import register_section
from .dialogs import TodoDialog, CategoryDialog, SettingsDialog


class CoreSettings:
    """Settings section for core app preferences (language, theme, font, etc.)."""

    def get_defaults(self):
        return {
            "language": "en",
            "theme": "light",
            "font_size": "medium",
            "always_on_top": False,
            "auto_sort": False,
        }

    def build_ui(self, parent, row, t, settings):
        # Language
        ttk.Label(parent, text="Language:").grid(row=row, column=0, sticky="w", pady=4)
        lang_frame = ttk.Frame(parent)
        lang_frame.grid(row=row, column=1, sticky="w", pady=4, padx=(8, 0))
        self._lang_setting = settings["language"]
        self._lang_label = ttk.Label(lang_frame, text=t("language"))
        self._lang_label.pack(side="left")
        ttk.Button(lang_frame, text="⇄", width=3, command=lambda: self._toggle_lang(settings)).pack(side="left", padx=(8, 0))
        row += 1

        # Theme
        ttk.Label(parent, text=t("theme")).grid(row=row, column=0, sticky="w", pady=4)
        self.theme_var = tk.StringVar(value=settings["theme"])
        theme_frame = ttk.Frame(parent)
        theme_frame.grid(row=row, column=1, sticky="w", pady=4, padx=(8, 0))
        ttk.Radiobutton(theme_frame, text=t("light"), variable=self.theme_var, value="light").pack(side="left")
        ttk.Radiobutton(theme_frame, text=t("dark"), variable=self.theme_var, value="dark").pack(side="left", padx=(12, 0))
        row += 1

        # Font size
        ttk.Label(parent, text=t("font_size")).grid(row=row, column=0, sticky="w", pady=4)
        self.font_var = tk.StringVar(value=settings["font_size"])
        font_frame = ttk.Frame(parent)
        font_frame.grid(row=row, column=1, sticky="w", pady=4, padx=(8, 0))
        ttk.Radiobutton(font_frame, text=t("small"), variable=self.font_var, value="small").pack(side="left")
        ttk.Radiobutton(font_frame, text=t("medium_s"), variable=self.font_var, value="medium").pack(side="left", padx=(12, 0))
        ttk.Radiobutton(font_frame, text=t("large"), variable=self.font_var, value="large").pack(side="left", padx=(12, 0))
        row += 1

        # Always on top
        self.topmost_var = tk.BooleanVar(value=settings["always_on_top"])
        ttk.Checkbutton(parent, text=t("always_on_top"), variable=self.topmost_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4
        )
        row += 1

        # Auto-sort
        self.autosort_var = tk.BooleanVar(value=settings["auto_sort"])
        ttk.Checkbutton(parent, text=t("auto_sort"), variable=self.autosort_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4
        )
        row += 1

        return row

    def _toggle_lang(self, settings):
        new_lang = "zh" if self._lang_setting == "en" else "en"
        self._lang_setting = new_lang
        settings["language"] = new_lang
        preview_t = get_translator(new_lang)
        self._lang_label.config(text=preview_t("language"))

    def collect(self):
        return {
            "language": self._lang_setting,
            "theme": self.theme_var.get(),
            "font_size": self.font_var.get(),
            "always_on_top": self.topmost_var.get(),
            "auto_sort": self.autosort_var.get(),
        }


register_section(CoreSettings())


class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.geometry("750x500")
        self.root.minsize(600, 400)

        self.todos = load_todos()
        self.categories = load_categories()
        self.settings = load_settings()
        self.score_data = load_score()
        self.lang = self.settings.get("language", "en")
        self.t = get_translator(self.lang)
        self.sort_asc = True
        self.view_mode = "ddl"  # "ddl" or "quadrant"
        self._q_id_map = {}  # quadrant listbox index -> todo id mapping

        self._build_ui()
        self._refresh_list()

        # Apply persisted settings
        self._apply_theme()
        self._apply_font()
        self.root.attributes("-topmost", self.settings.get("always_on_top", False))

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # ── Top toolbar ──
        self.toolbar = ttk.Frame(self.root, padding=(8, 4))
        self.toolbar.pack(fill="x")

        self.filter_label = ttk.Label(self.toolbar, text=self.t("filter"))
        self.filter_label.pack(side="left")
        self.filter_var = tk.StringVar(value=self.t("all"))
        self.filter_combo = ttk.Combobox(
            self.toolbar, textvariable=self.filter_var,
            values=[self.t("all")] + self.categories, state="readonly", width=12
        )
        self.filter_combo.pack(side="left", padx=(4, 12))
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_list())

        self.btn_add = ttk.Button(self.toolbar, text=self.t("add"), command=self._add_todo)
        self.btn_add.pack(side="left", padx=2)
        self.btn_edit = ttk.Button(self.toolbar, text=self.t("edit"), command=self._edit_todo)
        self.btn_edit.pack(side="left", padx=2)
        self.btn_delete = ttk.Button(self.toolbar, text=self.t("delete"), command=self._delete_todo)
        self.btn_delete.pack(side="left", padx=2)
        self.btn_toggle = ttk.Button(self.toolbar, text=self.t("toggle_done"), command=self._toggle_done)
        self.btn_toggle.pack(side="left", padx=2)

        # Right side
        self.btn_categories = ttk.Button(self.toolbar, text=self.t("categories"), command=self._manage_categories)
        self.btn_categories.pack(side="right", padx=2)
        self.btn_sort = ttk.Button(self.toolbar, text=self.t("sort_by_deadline"), command=self._toggle_sort)
        self.btn_sort.pack(side="right", padx=2)
        self.sort_label = ttk.Label(self.toolbar, text="▲")
        self.sort_label.pack(side="right")

        # View toggle button
        self.btn_view = ttk.Button(self.toolbar, text=self.t("view_ddl"), command=self._toggle_view)
        self.btn_view.pack(side="right", padx=2)

        # Settings button
        self.btn_settings = ttk.Button(self.toolbar, text=self.t("settings"), command=self._open_settings)
        self.btn_settings.pack(side="right", padx=(2, 12))

        # ── Treeview ──
        columns = ("quadrant", "category", "title", "deadline", "status")
        self.tree_frame = ttk.Frame(self.root, padding=(8, 0, 8, 4))
        self.tree_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", selectmode="browse")
        self._update_tree_headings()

        self.tree.column("quadrant", width=140, minwidth=100)
        self.tree.column("category", width=100, minwidth=80)
        self.tree.column("title", width=300, minwidth=150)
        self.tree.column("deadline", width=140, minwidth=100)
        self.tree.column("status", width=80, minwidth=60)
        self.tree.column("#0", width=25, minwidth=25)

        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self._edit_todo())

        # Tags for coloring
        self.tree.tag_configure("done", foreground="gray")
        self.tree.tag_configure("overdue", foreground="red")
        self.tree.tag_configure("normal", foreground="black")

        # ── Quadrant view (2x2 grid) ──
        self.quadrant_frame = ttk.Frame(self.root, padding=(8, 0, 8, 4))

        self.q_frames = {}
        self.q_headers = {}
        self.q_header_labels = {}
        self.q_listboxes = {}

        quadrant_defs = [
            ("q1", True, True, 0, 0),
            ("q2", True, False, 0, 1),
            ("q3", False, True, 1, 0),
            ("q4", False, False, 1, 1),
        ]
        for qid, important, urgent, r, c in quadrant_defs:
            frame = ttk.Frame(self.quadrant_frame, padding=2)
            frame.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
            self.quadrant_frame.rowconfigure(r, weight=1)
            self.quadrant_frame.columnconfigure(c, weight=1)

            header = tk.Frame(frame)
            header.pack(fill="x")
            label = tk.Label(header, text="", font=("TkDefaultFont", 10, "bold"))
            label.pack(side="left", padx=6, pady=3)

            lb = tk.Listbox(frame, selectmode="browse", activestyle="none",
                            highlightthickness=0, borderwidth=1, relief="solid")
            lb.pack(fill="both", expand=True, pady=(2, 0))

            self.q_frames[qid] = frame
            self.q_headers[qid] = header
            self.q_header_labels[qid] = label
            self.q_listboxes[qid] = lb

            lb.bind("<Double-1>", lambda e, q=qid: self._edit_from_quadrant(q))

        # ── Status bar ──
        self.status_var = tk.StringVar(value=self.t("status_ready"))
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w", padding=(8, 2))
        status_bar.pack(fill="x", side="bottom")

    def _update_tree_headings(self):
        self.tree.heading("quadrant", text=self.t("col_quadrant"))
        self.tree.heading("category", text=self.t("col_category"))
        self.tree.heading("title", text=self.t("col_title"))
        self.tree.heading("deadline", text=self.t("col_deadline"))
        self.tree.heading("status", text=self.t("col_status"))

    def _open_settings(self):
        dlg = SettingsDialog(self.root, self.t, self.settings)
        self.root.wait_window(dlg)
        if dlg.result:
            old_lang = self.lang
            self.settings.update(dlg.result)
            save_settings(self.settings)
            self.lang = self.settings["language"]
            self.t = get_translator(self.lang)
            if self.lang != old_lang:
                self._apply_language()
            self._apply_theme()
            self._apply_font()
            self.root.attributes("-topmost", self.settings["always_on_top"])

    def _apply_theme(self):
        style = ttk.Style()
        theme = self.settings.get("theme", "light")
        if theme == "dark":
            bg = "#2b2b2b"
            fg = "#e0e0e0"
            field_bg = "#1e1e1e"
            select_bg = "#404040"
            tree_bg = "#1e1e1e"
            tree_fg = "#e0e0e0"
            self.tree.tag_configure("done", foreground="#888888")
            self.tree.tag_configure("overdue", foreground="#ff6b6b")
            self.tree.tag_configure("normal", foreground="#e0e0e0")
            self.tree.tag_configure("header", foreground="#5b9bd5", font=("TkDefaultFont", 11, "bold"))
        else:
            bg = "#f0f0f0"
            fg = "black"
            field_bg = "white"
            select_bg = "#0078d7"
            tree_bg = "white"
            tree_fg = "black"
            self.tree.tag_configure("done", foreground="gray")
            self.tree.tag_configure("overdue", foreground="red")
            self.tree.tag_configure("normal", foreground="black")
            self.tree.tag_configure("header", foreground="#0078d7", font=("TkDefaultFont", 11, "bold"))

        style.theme_use("default")
        style.configure(".", background=bg, foreground=fg, fieldbackground=field_bg)
        style.configure("Treeview", background=tree_bg, foreground=tree_fg, fieldbackground=tree_bg, rowheight=28)
        style.configure("Treeview.Heading", background=bg, foreground=fg)
        style.map("Treeview", background=[("selected", select_bg)], foreground=[("selected", "white")])
        style.configure("TLabel", background=bg, foreground=fg)
        style.configure("TFrame", background=bg)
        style.configure("TButton", background=bg, foreground=fg)
        style.configure("TCombobox", fieldbackground=field_bg, foreground=fg)
        style.map("TCombobox", fieldbackground=[("readonly", field_bg)])

        self.root.configure(bg=bg)
        self.toolbar.configure(style="TFrame")
        self.tree_frame.configure(style="TFrame")

        # Quadrant colors
        if theme == "dark":
            q_colors = {
                "q1": ("#1b3a1b", "#81c784"),
                "q2": ("#1a2a3a", "#64b5f6"),
                "q3": ("#3a2a1a", "#ffb74d"),
                "q4": ("#2a2a2a", "#9e9e9e"),
            }
            list_bg = "#1e1e1e"
            list_fg = "#e0e0e0"
            list_select_bg = "#404040"
        else:
            q_colors = {
                "q1": ("#e8f5e9", "#2e7d32"),
                "q2": ("#e3f2fd", "#1565c0"),
                "q3": ("#fff3e0", "#e65100"),
                "q4": ("#f5f5f5", "#616161"),
            }
            list_bg = "#ffffff"
            list_fg = "#333333"
            list_select_bg = "#0078d7"

        for qid, (header_bg, header_fg) in q_colors.items():
            self.q_headers[qid].configure(bg=header_bg)
            self.q_header_labels[qid].configure(bg=header_bg, fg=header_fg)
            lb = self.q_listboxes[qid]
            lb.configure(bg=list_bg, fg=list_fg,
                         selectbackground=list_select_bg,
                         selectforeground="white")

    def _apply_font(self):
        size = FONT_SIZE_MAP.get(self.settings.get("font_size", "medium"), 11)
        row_height = size + 12

        font = tkfont.nametofont("TkDefaultFont")
        font.configure(size=size)
        tkfont.nametofont("TkTextFont").configure(size=size)
        tkfont.nametofont("TkMenuFont").configure(size=size)

        style = ttk.Style()
        style.configure("Treeview", font=("TkDefaultFont", size), rowheight=row_height)
        style.configure("Treeview.Heading", font=("TkDefaultFont", size, "bold"))

    def _apply_language(self):
        """Rebuild all UI text for the current language."""
        self.root.title(self.t("app_title"))

        # Toolbar buttons
        self.filter_label.config(text=self.t("filter"))
        self.btn_add.config(text=self.t("add"))
        self.btn_edit.config(text=self.t("edit"))
        self.btn_delete.config(text=self.t("delete"))
        self.btn_toggle.config(text=self.t("toggle_done"))
        self.btn_categories.config(text=self.t("categories"))
        self.btn_sort.config(text=self.t("sort_by_deadline"))
        self.btn_settings.config(text=self.t("settings"))
        self.btn_view.config(text=self.t("view_quadrant" if self.view_mode == "ddl" else "view_ddl"))

        # Update filter combobox values
        all_label = self.t("all")
        self.filter_combo["values"] = [all_label] + self.categories
        current = self.filter_var.get()
        if current in ("All", "全部"):
            self.filter_var.set(all_label)

        # Treeview headings
        self._update_tree_headings()

        # Refresh the list to update status text and status column
        self._refresh_list()

    def _make_row_values(self, td, today):
        """Build display values and tag for a single todo."""
        is_done = td.get("completed", False)
        is_overdue = not is_done and td["deadline"] < today

        deadline_str = td["deadline"]
        if td.get("deadline_time"):
            deadline_str += " " + td["deadline_time"]

        if is_done:
            status = self.t("done")
        elif is_overdue:
            status = self.t("overdue")
        else:
            status = self.t("pending")
        tag = "done" if is_done else "overdue" if is_overdue else "normal"

        q_key = get_quadrant_key(td.get("important", True), td.get("urgent", True))
        quadrant_label = self.t(q_key)

        values = (quadrant_label, td["category"], td["title"], deadline_str, status)
        return values, tag

    def _refresh_list(self):
        filter_cat = self.filter_var.get()
        all_label = self.t("all")
        today = date.today().isoformat()

        self._check_overdue_penalties(today)

        display_todos = []
        for td in self.todos:
            if filter_cat != all_label and td["category"] != filter_cat:
                continue
            display_todos.append(td)

        if self.view_mode == "quadrant":
            self._refresh_quadrants(display_todos, today)
        else:
            self._refresh_treeview(display_todos, today)

        total = len(self.todos)
        done = sum(1 for td in self.todos if td.get("completed"))
        score = self.score_data["score"]
        rank = self.t(get_rank(score))
        status_text = self.t("status_fmt").format(total=total, done=done, pending=total - done)
        status_text += "  |  " + self.t("points_fmt").format(score=score, rank=rank)
        self.status_var.set(status_text)

    def _refresh_treeview(self, display_todos, today):
        """Refresh the flat Treeview (DDL mode)."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.quadrant_frame.pack_forget()
        self.tree_frame.pack(fill="both", expand=True)
        self.tree.config(show="headings")

        display_todos.sort(key=lambda x: x["deadline"], reverse=not self.sort_asc)

        for td in display_todos:
            values, tag = self._make_row_values(td, today)
            self.tree.insert("", "end", iid=td["id"], values=values, tags=(tag,))

    def _refresh_quadrants(self, display_todos, today):
        """Refresh the 2x2 quadrant grid view."""
        self.tree_frame.pack_forget()
        self.quadrant_frame.pack(fill="both", expand=True)

        q_map = [
            ("q1", True, True),
            ("q2", True, False),
            ("q3", False, True),
            ("q4", False, False),
        ]
        for qid, imp, urg in q_map:
            group = [td for td in display_todos
                     if td.get("important", True) == imp
                     and td.get("urgent", True) == urg]
            group.sort(key=lambda x: x["deadline"], reverse=not self.sort_asc)

            q_key = get_quadrant_key(imp, urg)
            self.q_header_labels[qid].config(
                text=f"{self.t(q_key)} ({len(group)})")

            lb = self.q_listboxes[qid]
            lb.delete(0, "end")
            self._q_id_map[qid] = []

            for td in group:
                is_done = td.get("completed", False)
                is_overdue = not is_done and td["deadline"] < today
                status = "✓" if is_done else ("!" if is_overdue else "·")
                deadline_str = td["deadline"]
                if td.get("deadline_time"):
                    deadline_str += " " + td["deadline_time"]
                display = f" {status}  {td['title']}  —  {deadline_str}"
                lb.insert("end", display)
                self._q_id_map[qid].append(td["id"])

                idx = lb.size() - 1
                if is_done:
                    lb.itemconfig(idx, fg="#999999")
                elif is_overdue:
                    lb.itemconfig(idx, fg="#e53935")

    def _get_selected_id(self):
        if self.view_mode == "quadrant":
            for qid, lb in self.q_listboxes.items():
                sel = lb.curselection()
                if sel:
                    return self._q_id_map[qid][sel[0]]
            messagebox.showinfo(self.t("info"), self.t("select_first"))
            return None
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(self.t("info"), self.t("select_first"))
            return None
        return sel[0]

    def _find_todo(self, todo_id):
        for td in self.todos:
            if td["id"] == todo_id:
                return td
        return None

    def _add_todo(self):
        dlg = TodoDialog(self.root, self.categories, self.t, title_key="add_todo")
        self.root.wait_window(dlg)
        if dlg.result:
            todo = {
                "id": str(uuid.uuid4()),
                "title": dlg.result["title"],
                "category": dlg.result["category"],
                "deadline": dlg.result["deadline"],
                "deadline_time": dlg.result["deadline_time"],
                "important": dlg.result.get("important", True),
                "urgent": dlg.result.get("urgent", True),
                "completed": False,
                "created_at": datetime.now().isoformat(),
            }
            if self.settings.get("auto_sort", False):
                insert_idx = 0
                for i, t in enumerate(self.todos):
                    if t["deadline"] <= todo["deadline"]:
                        insert_idx = i + 1
                self.todos.insert(insert_idx, todo)
            else:
                self.todos.append(todo)
            save_todos(self.todos)
            self._change_score(1, show_dialog=False)
            self._refresh_list()

    def _edit_todo(self):
        todo_id = self._get_selected_id()
        if not todo_id:
            return
        todo = self._find_todo(todo_id)
        if not todo:
            return
        dlg = TodoDialog(self.root, self.categories, self.t, title_key="edit_todo", todo=todo)
        self.root.wait_window(dlg)
        if dlg.result:
            todo["title"] = dlg.result["title"]
            todo["category"] = dlg.result["category"]
            todo["deadline"] = dlg.result["deadline"]
            todo["deadline_time"] = dlg.result["deadline_time"]
            todo["important"] = dlg.result.get("important", True)
            todo["urgent"] = dlg.result.get("urgent", True)
            save_todos(self.todos)
            self._refresh_list()

    def _edit_from_quadrant(self, qid):
        """Handle double-click on a quadrant listbox item."""
        lb = self.q_listboxes[qid]
        sel = lb.curselection()
        if not sel:
            return
        todo_id = self._q_id_map[qid][sel[0]]
        todo = self._find_todo(todo_id)
        if not todo:
            return
        dlg = TodoDialog(self.root, self.categories, self.t, title_key="edit_todo", todo=todo)
        self.root.wait_window(dlg)
        if dlg.result:
            todo["title"] = dlg.result["title"]
            todo["category"] = dlg.result["category"]
            todo["deadline"] = dlg.result["deadline"]
            todo["deadline_time"] = dlg.result["deadline_time"]
            todo["important"] = dlg.result.get("important", True)
            todo["urgent"] = dlg.result.get("urgent", True)
            save_todos(self.todos)
            self._refresh_list()

    def _delete_todo(self):
        todo_id = self._get_selected_id()
        if not todo_id:
            return
        todo = self._find_todo(todo_id)
        if not todo:
            return
        if messagebox.askyesno(self.t("confirm"), self.t("delete_confirm").format(title=todo["title"])):
            self.todos = [td for td in self.todos if td["id"] != todo_id]
            save_todos(self.todos)
            self._refresh_list()

    def _toggle_done(self):
        todo_id = self._get_selected_id()
        if not todo_id:
            return
        todo = self._find_todo(todo_id)
        if todo:
            was_done = todo.get("completed", False)
            todo["completed"] = not was_done
            save_todos(self.todos)
            if not was_done and todo["completed"]:
                # Completing a task: +5 base
                messages = [self.t("score_complete")]
                self._change_score(5, show_dialog=False)
                # Bonus check: completed within first half of deadline window
                if self._is_within_half_deadline(todo):
                    messages.append(self.t("score_bonus"))
                    self._change_score(5, show_dialog=False)
                messagebox.showinfo(self.t("info"), "\n".join(messages))
            self._refresh_list()

    def _change_score(self, delta, show_dialog=True):
        self.score_data["score"] += delta
        save_score(self.score_data)
        if show_dialog:
            rank = self.t(get_rank(self.score_data["score"]))
            messagebox.showinfo(self.t("info"),
                self.t("score_notification").format(
                    change=f"+{delta}" if delta > 0 else str(delta),
                    total=self.score_data["score"], rank=rank))

    def _is_within_half_deadline(self, todo):
        """Check if task was completed within the first half of the deadline window."""
        created = todo.get("created_at", "")
        deadline = todo.get("deadline", "")
        if not created or not deadline:
            return False
        try:
            created_dt = datetime.fromisoformat(created)
            deadline_dt = datetime.fromisoformat(deadline + "T23:59:59")
            total_window = (deadline_dt - created_dt).total_seconds()
            if total_window <= 0:
                return False
            elapsed = (datetime.now() - created_dt).total_seconds()
            return elapsed <= total_window / 2
        except (ValueError, TypeError):
            return False

    def _check_overdue_penalties(self, today):
        """Penalize overdue incomplete tasks that haven't been penalized yet."""
        penalized = self.score_data.get("penalized_ids", [])
        changed = False
        for td in self.todos:
            if td.get("completed", False):
                continue
            if td["deadline"] >= today:
                continue
            if td["id"] in penalized:
                continue
            penalized.append(td["id"])
            self._change_score(-5, show_dialog=True)
            changed = True
        if changed:
            self.score_data["penalized_ids"] = penalized
            save_score(self.score_data)

    def _toggle_sort(self):
        self.sort_asc = not self.sort_asc
        self.sort_label.config(text="▲" if self.sort_asc else "▼")
        self._refresh_list()

    def _toggle_view(self):
        self.view_mode = "quadrant" if self.view_mode == "ddl" else "ddl"
        self.btn_view.config(text=self.t("view_quadrant" if self.view_mode == "ddl" else "view_ddl"))
        self._refresh_list()

    def _manage_categories(self):
        dlg = CategoryDialog(self.root, self.categories, self.t)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            self.categories = dlg.result
            save_categories(self.categories)
            # Update filter dropdown
            current = self.filter_var.get()
            all_label = self.t("all")
            new_values = [all_label] + self.categories
            self.filter_combo["values"] = new_values
            if current not in new_values and current not in ("All", "全部"):
                self.filter_var.set(all_label)
            self._refresh_list()

    def _on_close(self):
        save_todos(self.todos)
        save_score(self.score_data)
        self.root.destroy()
