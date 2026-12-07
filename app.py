"""SQL GUI Controller • Python 3.10+ • pip install "PyMySQL[rsa]>=1.1.2" """
import csv
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path
import pymysql

NAVY, INK, MUTED = "#13233b", "#192e48", "#556b84"
BG, BLUE, RED = "#f1f5fa", "#255cdf", "#bd374b"
PAGE = 100


def quote(name):
    return "`" + name.replace("`", "``") + "`"


def bar(parent, color=BG, padding=0):
    frame = tk.Frame(parent, bg=color)
    frame.pack(fill="x", pady=padding)
    return frame


def label(parent, text, size=10, color=INK, bold=False, **pack):
    widget = tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                      font=("Segoe UI", size, "bold" if bold else "normal"))
    widget.pack(anchor="w", **pack)
    return widget


def button(parent, text, command, color="white", **pack):
    dark = color != "white"
    widget = tk.Button(parent, text=text, command=command, bg=color,
                       fg="white" if dark else INK, relief="flat", bd=0,
                       cursor="hand2", padx=12, pady=7, disabledforeground="#95a5b9",
                       activebackground="#dbe8ff", activeforeground=INK)
    pack.setdefault("side", "left")
    widget.pack(**pack)
    return widget


def entry(parent, initial="", **opts):
    field = ttk.Entry(parent, **opts)
    field.insert(0, initial)
    field.pack(fill="x", pady=(3, 10))
    return field


def scroll_area(parent):
    box = tk.Frame(parent, bg="white")
    box.pack(fill="both", expand=True)
    canvas = tk.Canvas(box, bg="white", highlightthickness=0, height=300, width=540)
    scroll = ttk.Scrollbar(box, command=canvas.yview)
    scroll.pack(side="right", fill="y")
    canvas.configure(yscrollcommand=scroll.set)
    canvas.pack(fill="both", expand=True)
    body = tk.Frame(canvas, bg="white")
    canvas.create_window(0, 0, window=body, anchor="nw")
    body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    return body


class Controller(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SQL GUI Controller")
        self.option_add("*Font", "{Segoe UI} 10")
        self.option_add("*Button.highlightThickness", 0)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)
        style.configure("Treeview", rowheight=32, borderwidth=0, foreground=INK)
        style.configure("Treeview.Heading", background="#e4ecf7", foreground=INK,
                        padding=7, relief="flat", font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#caddff")],
                  foreground=[("selected", INK)])
        self.conn = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.login()

    def report_callback_exception(self, kind, error, trace):
        messagebox.showerror("Operation failed", str(error), parent=self.grab_current() or self)

    def reset(self, color):
        for child in self.winfo_children():
            child.destroy()
        self.configure(bg=color)

    def close(self):
        if self.conn and self.conn.open:
            self.conn.close()
        self.destroy()

    def login(self):
        if self.conn and self.conn.open:
            self.conn.close()
        self.conn = None
        self.unbind("<Control-Return>")
        self.unbind("<F5>")
        self.reset(NAVY)
        self.minsize(490, 580)
        self.geometry("820x660")
        card = tk.Frame(self, bg="white", padx=38, pady=30)
        card.place(relx=.5, rely=.5, anchor="center")
        label(card, "SQL   /   CONTROLLER", 10, BLUE, True)
        label(card, "Connect to MySQL", 21, INK, True, pady=10)
        self.fields = []
        for title, default in [("Host", "localhost"), ("Port", "3306"),
                               ("Username", "root"), ("Password", "")]:
            label(card, title, color=MUTED)
            field = entry(card, default, width=36, show="*" if title == "Password" else "")
            field.bind("<Return>", lambda e: self.connect())
            self.fields.append(field)
        self.fields[-1].focus_set()
        button(card, "Connect   →", self.connect, BLUE, side="top", fill="x", pady=8)
        label(card, "Passwords are never saved to disk.", 9, MUTED)

    def connect(self):
        host, port, user, password = [f.get() for f in self.fields]
        self.conn = pymysql.connect(host=host.strip(), port=int(port), user=user.strip(),
                                    password=password, autocommit=True, connect_timeout=6,
                                    charset="utf8mb4", local_infile=False)
        self.workspace(user + "@" + host)

    def query(self, sql, params=None):
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            names = [d[0] for d in cur.description or ()]
            return names, cur.fetchall(), cur.rowcount

    def workspace(self, account):
        self.reset(BG)
        self.minsize(1030, 660)
        self.geometry("1190x750")
        self.table = ""
        self.offset = 0
        self.history = []
        side = tk.Frame(self, bg=NAVY, padx=16, pady=20, width=245)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        label(side, "SQL  /  Controller", 15, "white", True)
        label(side, account, 9, "#abc2e1", pady=(5, 22))
        button(side, "Disconnect", self.login, "#263d5a", side="bottom", fill="x")
        label(side, "DATABASE", 9, "#abc2e1", True)
        self.db = ttk.Combobox(side, state="readonly")
        self.db.pack(fill="x", pady=8)
        self.db.bind("<<ComboboxSelected>>", lambda e: self.tables())
        button(side, "+  New database", self.new_database, "#263d5a", side="top", fill="x")
        label(side, "TABLES & VIEWS", 9, "#abc2e1", True, pady=(26, 8))
        button(side, "+  Create table", self.builder, BLUE, side="bottom", fill="x", pady=12)
        self.objects = tk.Listbox(side, bg=NAVY, fg="white", selectbackground=BLUE, selectforeground="white",
                                  bd=0, highlightthickness=0, activestyle="none",
                                  exportselection=False, font=("Segoe UI", 12))
        track = ttk.Scrollbar(side, command=self.objects.yview)
        track.pack(side="right", fill="y")
        self.objects.configure(yscrollcommand=track.set)
        self.objects.pack(fill="both", expand=True)
        self.objects.bind("<<ListboxSelect>>", self.select)
        main = tk.Frame(self, bg=BG, padx=20, pady=16)
        main.pack(fill="both", expand=True)
        head = bar(main)
        button(head, "Refresh  F5", self.refresh, side="right")
        button(head, "Advanced SQL", self.advanced, BLUE, side="right", padx=8)
        self.title_label = label(head, "Workspace", 18, INK, True, side="left")
        tools = bar(main, padding=10)
        for name, fn in [("Data", self.browse), ("Structure", self.structure),
                         ("Indexes", self.indexes), ("+ Column", lambda: self.builder(True)),
                         ("Rename", self.rename), ("Drop table", self.drop)]:
            button(tools, name, fn, RED if name == "Drop table" else "white", padx=(0, 5))
        editbar = bar(main)
        label(editbar, "SQL EDITOR    /    Autocommit on", 9, MUTED, True, side="left")
        button(editbar, "Run   Ctrl+Enter", self.run_sql, BLUE, side="right")
        button(editbar, "Save", self.save, side="right", padx=5)
        button(editbar, "Open", self.load, side="right")
        self.recent = ttk.Combobox(editbar, width=15, state="readonly")
        self.recent.set("History")
        self.recent.pack(side="right", padx=6)
        self.recent.bind("<<ComboboxSelected>>", lambda e: self.write(self.recent.get()))
        editor_box = bar(main, "white", 8)
        self.editor = tk.Text(editor_box, height=5, font=("Consolas", 11), bg="white", fg="#204c91",
                              padx=12, pady=10, relief="flat", undo=True, wrap="word")
        track = ttk.Scrollbar(editor_box, command=self.editor.yview)
        track.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=track.set)
        self.editor.pack(fill="x")
        self.write("SELECT VERSION() AS server_version;")
        self.bind("<Control-Return>", lambda e: self.run_sql())
        self.bind("<F5>", lambda e: self.refresh())
        actions = bar(main, padding=5)
        self.search = ttk.Entry(actions, width=18)
        self.search.pack(side="left")
        self.search.bind("<Return>", lambda e: self.browse())
        button(actions, "Search table", self.browse, padx=4)
        button(actions, "Export CSV", self.export, side="right")
        self.actions = [button(actions, name, fn, color, padx=3) for name, fn, color in [
            ("+ Row", self.form, BLUE), ("Edit", lambda: self.form(True), "white"),
            ("Delete", self.delete_row, RED)]]
        foot = bar(main)
        foot.pack(side="bottom", pady=(10, 0))
        self.next = button(foot, "Next →", lambda: self.browse(1), side="right")
        self.prev = button(foot, "← Previous", lambda: self.browse(-1), side="right", padx=6)
        self.status = label(foot, "", 10, MUTED, side="left")
        grid = tk.Frame(main)
        grid.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(grid, show="headings", selectmode="browse", height=4)
        for axis, side, fill in [("x", "bottom", "x"), ("y", "right", "y")]:
            scroll = ttk.Scrollbar(grid, orient="horizontal" if axis == "x" else "vertical",
                                   command=getattr(self.tree, axis + "view"))
            scroll.pack(side=side, fill=fill)
            self.tree.configure(**{axis + "scrollcommand": scroll.set})
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("stripe", background="#f6f9fd")
        self.tree.bind("<Double-1>", lambda e: self.form(True) if self.editable else None)
        self.tree.bind("<Control-c>", self.copy)
        self.refresh()

    def refresh(self, database=None):
        names = [r[0] for r in self.query("SHOW DATABASES")[1]]
        self.db["values"] = names
        current = database or self.db.get()
        self.db.set(current if current in names else "")
        self.tables(self.table if current == self.db.get() else "")

    def tables(self, target=""):
        self.table = ""
        self.objects.delete(0, "end")
        self.search.delete(0, "end")
        self.title_label.configure(text=self.db.get() or "Workspace")
        self.display([], [], "Choose a database and table, or run SQL.")
        if self.db.get():
            self.conn.select_db(self.db.get())
            self.kinds = dict(self.query("SHOW FULL TABLES")[1])
            for i, name in enumerate(self.kinds):
                self.objects.insert("end", name)
                if name == target:
                    self.objects.selection_set(i)
                    self.objects.see(i)
            self.select()

    def select(self, event=None):
        selected = self.objects.curselection()
        if selected:
            self.table = self.objects.get(selected[0])
            self.title_label.configure(text=self.table)
            self.search.delete(0, "end")
            self.display([], [], "Loading table…")
            self.browse()

    def ref(self):
        if not self.table:
            raise ValueError("Select a table first.")
        return quote(self.db.get()) + "." + quote(self.table)

    def display(self, names, rows, message, data=False, more=False):
        self.names, self.rows = names, rows
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = list(range(len(names)))
        for i, name in enumerate(names):
            self.tree.heading(i, text=name)
            self.tree.column(i, width=max(145, min(350, 12 * len(name))))
        for i, row in enumerate(rows):
            values = ["NULL" if v is None else str(v)[:500] for v in row]
            self.tree.insert("", "end", iid=str(i), values=values, tags=("stripe" if i % 2 else "",))
        writable = data and self.kinds[self.table] == "BASE TABLE"
        self.editable = writable
        if writable and not self.keys:
            message += "   •   No primary key — matching all columns"
        for widget, enabled in zip(self.actions + [self.prev, self.next],
                                   [writable, self.editable, self.editable, data and self.offset > 0, more]):
            widget.configure(state="normal" if enabled else "disabled")
        self.status.configure(text=message)

    def browse(self, step=0):
        ref = self.ref()
        cols = self.query("SHOW COLUMNS FROM " + ref)[1]
        keys = [c[0] for c in cols if c[3] == "PRI"]
        term = self.search.get()
        offset = max(0, self.offset + step * PAGE) if step and term == getattr(self, "term", "") else 0
        sql = "SELECT * FROM " + ref
        args = None
        if term:
            tests = ["INSTR(CAST(" + quote(c[0]).replace("%", "%%") + " AS CHAR), %s)" for c in cols]
            sql = sql.replace("%", "%%") + " WHERE " + " OR ".join(tests)
            args = [term] * len(cols)
        if keys:
            order = ", ".join(map(quote, keys))
            sql += " ORDER BY " + (order.replace("%", "%%") if args else order)
        names, rows, _ = self.query(sql + f" LIMIT {PAGE+1} OFFSET {offset}", args)
        self.cols = [c for c in cols if c[0] in names]
        self.keys = keys if all(k in names for k in keys) else []
        self.offset, self.term = offset, term
        self.display(names, rows[:PAGE], f"Page {offset//PAGE+1}    •    {min(PAGE,len(rows))} rows",
                     True, len(rows) > PAGE)

    def show(self, sql):
        names, rows, count = self.query(sql)
        self.display(names, rows[:1000], f"Showing {min(count,1000)} of {count} rows"
                     if names else f"Statement complete    •    {count} affected")

    def structure(self):
        self.show("SHOW FULL COLUMNS FROM " + self.ref())

    def indexes(self):
        self.show("SHOW INDEX FROM " + self.ref())

    def write(self, sql):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", sql)

    def run_sql(self):
        sql = (self.editor.get("sel.first", "sel.last") if self.editor.tag_ranges("sel")
               else self.editor.get("1.0", "end")).strip()
        if not sql:
            return
        if sql.split()[0].upper() not in ("SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"):
            if not messagebox.askyesno("Run SQL?", "Changes may be permanent. Run this statement?\n\n" + sql[:500]):
                return
        self.show(sql)
        self.history = ([sql] + [s for s in self.history if s != sql])[:30]
        self.recent["values"] = self.history
        self.recent.set("History")
        current = self.query("SELECT DATABASE()")[1][0][0] or ""
        if current != self.db.get() or sql.split()[0].upper() in ("ALTER", "RENAME", "CREATE", "DROP", "TRUNCATE"):
            result = self.names, self.rows, self.status["text"]
            if current != self.db.get():
                self.table = ""
            self.db.set(current)
            self.refresh(current)
            self.display(*result)

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".sql")
        if path:
            Path(path).write_text(self.editor.get("1.0", "end-1c"), encoding="utf-8")

    def load(self):
        path = filedialog.askopenfilename(filetypes=[("SQL", "*.sql"), ("All", "*")])
        if path:
            self.write(Path(path).read_text(encoding="utf-8-sig"))

    def export(self):
        if not self.names:
            raise ValueError("Open a table or query result first.")
        path = filedialog.asksaveasfilename(defaultextension=".csv")
        if path:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(self.names)
                writer.writerows(self.rows)
            self.status.configure(text=f"Exported {len(self.rows)} displayed rows")

    def selected(self):
        selection = self.tree.selection()
        if not selection:
            raise ValueError("Select a row first.")
        return self.rows[int(selection[0])]

    def copy(self, event=None):
        self.clipboard_clear()
        self.clipboard_append("\t".join(map(str, self.selected())))

    def new_database(self):
        name = simpledialog.askstring("New database", "Database name:", parent=self)
        if name and name.strip():
            self.query("CREATE DATABASE " + quote(name.strip()))
            self.table = ""
            self.refresh(name.strip())

    def rename(self):
        ref = self.ref()
        name = simpledialog.askstring("Rename table", "New name:", parent=self)
        if name and name.strip():
            self.query("RENAME TABLE " + ref + " TO " + quote(self.db.get()) + "." + quote(name.strip()))
            self.tables(name.strip())

    def drop(self):
        ref = self.ref()
        kind = "VIEW" if self.kinds[self.table] == "VIEW" else "TABLE"
        if simpledialog.askstring("Permanent deletion", f"Type {self.table} to drop {ref}:", parent=self) == self.table:
            self.query("DROP " + kind + " " + ref)
            self.tables()

    def dialog(self, title):
        win = tk.Toplevel(self, bg="white", padx=20, pady=16)
        win.title(title)
        win.transient(self)
        win.grab_set()
        win.bind("<Escape>", lambda e: win.destroy())
        label(win, title, 16, INK, True, pady=(0, 12))
        return win

    def advanced(self):
        ref = self.ref()
        db = quote(self.db.get()) + "."
        columns = [r[0] for r in self.query("SHOW COLUMNS FROM " + ref)[1]]
        win = self.dialog("Advanced SQL")
        label(win, "Source   /   " + ref, color=MUTED)
        tabs = ttk.Notebook(win)
        tabs.pack(fill="both", expand=True, pady=12)
        builders = []

        def page(title, build):
            frame = tk.Frame(tabs, bg="white", padx=16, pady=12)
            tabs.add(frame, text="  " + title + "  ")
            builders.append(build)
            return frame

        def choice(parent, title, options):
            line = bar(parent, "white", 4)
            label(line, title, side="left")
            box = ttk.Combobox(line, values=list(options), width=31, state="readonly")
            box.pack(side="right", padx=(28, 0))
            box.current(0)
            return box

        def named(field):
            name = field.get().strip()
            if not name or len(name) > 64:
                raise ValueError("Enter a name of 1 to 64 characters.")
            return quote(name)

        def join_sql():
            left, right = "a." + quote(first.get()), "b." + quote(second.get())
            source = f"{ref} AS a"
            target = db + quote(other.get()) + " AS b"
            on = f" ON {left} = {right}"
            kind = join.get()
            if kind in ("UNION", "UNION ALL"):
                return f"SELECT {left} FROM {source}\n{kind}\nSELECT {right} FROM {target}\nLIMIT 500"
            if kind in ("EXISTS", "NOT EXISTS"):
                return (f"SELECT a.* FROM {source}\nWHERE {kind} "
                        f"(SELECT 1 FROM {target} WHERE {left} = {right})\nLIMIT 500")
            start = f"SELECT a.*, b.* FROM {source}\n"
            if kind == "FULL OUTER":
                return (start + "LEFT JOIN " + target + on + "\nUNION ALL\n" +
                        start + "RIGHT JOIN " + target + on + f"\nWHERE {left} IS NULL\nLIMIT 500")
            return start + kind + " JOIN " + target + ("" if kind == "CROSS" else on) + "\nLIMIT 500"

        links = page("Joins & sets", join_sql)
        join = choice(links, "Operation", ["INNER", "LEFT", "RIGHT", "FULL OUTER", "CROSS",
                                           "UNION", "UNION ALL", "EXISTS", "NOT EXISTS"])
        first = choice(links, "Source column   (a)", columns)
        other = choice(links, "Second table   (b)", self.kinds)
        second = choice(links, "Second column   (b)", columns)

        def update_columns(event=None):
            names = [r[0] for r in self.query("SHOW COLUMNS FROM " + db + quote(other.get()))[1]]
            second["values"] = names
            second.set(first.get() if first.get() in names else names[0])

        other.set(next((t for t in self.kinds if t != self.table), self.table))
        other.bind("<<ComboboxSelected>>", update_columns)
        update_columns()
        label(links, "Choose the same table for a self join. CROSS ignores column choices.", 9, MUTED, pady=10)

        def summary_sql():
            col = quote(metric.get())
            fn = function.get()
            value = {"COUNT rows": "COUNT(*)", "COUNT distinct": f"COUNT(DISTINCT {col})"}.get(fn, f"{fn}({col})")
            key = quote(group.get()) if group.current() else ""
            sql = f"SELECT {key + ', ' if key else ''}{value} AS result\nFROM {ref}"
            if key:
                sql += "\nGROUP BY " + key
            if minimum.get().strip():
                sql += f"\nHAVING COUNT(*) >= {int(minimum.get())}"
            return sql + "\nORDER BY  " + ("2" if key else "1") + " " + direction.get() + " LIMIT 500"

        stats = page("Summaries", summary_sql)
        function = choice(stats, "Function", ["COUNT rows", "COUNT distinct", "SUM", "AVG", "MIN", "MAX"])
        metric = choice(stats, "Value column", columns)
        group = choice(stats, "Group by", ["All rows"] + columns)
        direction = choice(stats, "Sort result", ["DESC", "ASC"])
        label(stats, "Minimum rows per group  (optional)")
        minimum = entry(stats)

        def filter_sql():
            col = quote(filter_col.get())
            op = operator.get()
            sql = "SELECT " + ("DISTINCT " + col if distinct.get() else "*") + " FROM " + ref
            if op != "Any":
                sql += f"\nWHERE {col} {op}"
                if op not in ("IS NULL", "IS NOT NULL"):
                    sql += " " + self.conn.escape(term.get())
            return sql + f"\nORDER BY {col} {order.get()} LIMIT 500"

        filters = page("Filter & sort", filter_sql)
        filter_col = choice(filters, "Column", columns)
        operator = choice(filters, "Condition", ["Any", "=", "<>", ">", ">=", "<", "<=", "LIKE", "NOT LIKE",
                                                 "IS NULL", "IS NOT NULL"])
        label(filters, "Value  (use % as a wildcard with LIKE)")
        term = entry(filters)
        order = choice(filters, "Order", ["ASC", "DESC"])
        distinct = tk.BooleanVar()
        ttk.Checkbutton(filters, text="Only distinct values of this column", variable=distinct).pack(anchor="w", pady=8)

        def schema_sql():
            col = quote(field.get())
            op = operation.get()
            alter = "ALTER TABLE " + ref + " "
            if op == "Drop column":
                return alter + "DROP COLUMN " + col
            if op == "Add primary key":
                return alter + f"ADD PRIMARY KEY ({col})"
            if op == "Show definition":
                return "SHOW CREATE TABLE " + ref
            if op == "Truncate table":
                return "TRUNCATE TABLE " + ref
            new = named(new_name)
            if op == "Rename column":
                return alter + f"RENAME COLUMN {col} TO {new}"
            if op == "Rename table":
                return f"RENAME TABLE {ref} TO {db}{new}"
            if op == "Copy structure":
                return f"CREATE TABLE {db}{new} LIKE {ref}"
            if op == "Copy with data":
                return f"CREATE TABLE {db}{new} AS SELECT * FROM {ref}"
            if op == "Create view":
                return f"CREATE VIEW {db}{new} AS SELECT * FROM {ref}"
            if op == "Drop index":
                return alter + "DROP INDEX " + new
            unique = "UNIQUE " if op == "Unique index" else ""
            return f"CREATE {unique}INDEX {new} ON {ref} ({col})"

        schema = page("Table & columns", schema_sql)
        operation = choice(schema, "Action", ["Rename column", "Rename table", "Create index", "Unique index",
                           "Drop index", "Add primary key", "Create view", "Copy structure", "Copy with data",
                           "Show definition", "Drop column", "Truncate table"])
        field = choice(schema, "Column (if needed)", columns)
        label(schema, "New name or index name  (if needed)")
        new_name = entry(schema)
        label(schema, "Copy with data omits indexes and constraints. Truncate removes all rows.", 9, MUTED)
        label(win, "Review the generated SQL in the editor before running it.", color=MUTED)

        def generate():
            sql = builders[tabs.index("current")]()
            win.destroy()
            self.write(sql + ";")
            self.editor.focus_set()

        button(win, "Send to SQL editor", generate, BLUE, side="right", pady=10)

    def builder(self, alter=False):
        if not self.db.get():
            raise ValueError("Select a database first.")
        if alter:
            self.ref()
        win = self.dialog("Add column" if alter else "Create table")
        if not alter:
            label(win, "Table name")
            name = entry(win)
        label(win, "Column name                 Type                          Primary key", color=MUTED)
        body = scroll_area(win)
        fields = []

        def add():
            row = bar(body, "white", 4)
            col = ttk.Entry(row, width=18)
            col.pack(side="left")
            dtype = ttk.Combobox(row, width=17, state="readonly", values=[
                "INT", "INT AUTO_INCREMENT", "BIGINT", "VARCHAR(255)", "TEXT",
                "DECIMAL(10,2)", "DOUBLE", "BOOLEAN", "DATE", "DATETIME", "TIMESTAMP", "JSON"])
            dtype.current(0)
            dtype.pack(side="left", padx=8)
            pk = tk.BooleanVar()
            ttk.Checkbutton(row, variable=pk).pack(side="left")
            item = (col, dtype, pk)
            fields.append(item)
            if not alter:
                def remove():
                    fields.remove(item)
                    row.destroy()
                button(row, "Remove", remove)

        def create():
            definitions, keys = [], []
            for col, dtype, pk in fields:
                if not col.get().strip():
                    raise ValueError("Enter each column name.")
                column = quote(col.get().strip())
                definitions.append(column + " " + dtype.get())
                if pk.get():
                    keys.append(column)
            if not definitions:
                raise ValueError("Add a column.")
            if alter:
                target = self.table
                sql = "ALTER TABLE " + self.ref() + " ADD COLUMN " + definitions[0]
                if keys:
                    sql += " PRIMARY KEY"
            else:
                target = name.get().strip()
                if not target:
                    raise ValueError("Enter a table name.")
                if keys:
                    definitions.append("PRIMARY KEY (" + ", ".join(keys) + ")")
                sql = "CREATE TABLE " + quote(self.db.get()) + "." + quote(target)
                sql += " (" + ", ".join(definitions) + ")"
            self.query(sql)
            win.destroy()
            self.tables(target)

        add()
        footer = bar(win, "white", 8)
        if not alter:
            button(footer, "+ Add column", add)
        button(footer, "Apply", create, BLUE, side="right")

    def change_row(self, sql, row, values):
        if not self.editable:
            raise ValueError("Open a table in Data first.")
        columns = self.keys or self.names
        clause = " AND ".join(quote(k).replace("%", "%%") + " <=> %s" for k in columns)
        where = " WHERE " + clause
        params = [row[self.names.index(k)] for k in columns]
        if self.keys:
            self.query(sql + where + " LIMIT 1", values + params)
            return

        # Avoid committing a transaction started by the user in the SQL editor.
        if not self.conn.get_autocommit() or self.conn.server_status & 1:
            raise ValueError("Finish your SQL transaction and enable autocommit first.")
        self.conn.begin()
        try:
            ref = self.ref().replace("%", "%%")
            matches = self.query("SELECT 1 FROM " + ref + where + " LIMIT 2 FOR UPDATE", params)[1]
            if not matches:
                raise ValueError("The row changed or disappeared. Refresh and select it again.")
            if len(matches) > 1:
                raise ValueError("Multiple rows match. No changes made. Add a unique primary key first.")
            self.query(sql + where + " LIMIT 1", values + params)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def delete_row(self):
        row = self.selected()
        details = {k: row[self.names.index(k)] for k in (self.keys or self.names)}
        if messagebox.askyesno("Delete row?", f"Delete from {self.ref()}?\n{str(details)[:500]}"):
            self.change_row("DELETE FROM " + self.ref().replace("%", "%%"), row, [])
            self.browse()

    def form(self, edit=False):
        original = self.selected() if edit else None
        win = self.dialog(("Edit row  /  " if edit else "Add row  /  ") + self.table)
        label(win, "Choose Value for an empty string, or NULL for a missing value.", color=MUTED)
        body = scroll_area(win)
        fields = {}
        for name, dtype, nullable, key, default, extra in self.cols:
            if "GENERATED" in extra.upper().replace("DEFAULT_GENERATED", ""):
                continue
            value = original[self.names.index(name)] if edit else None
            if isinstance(value, bytes):
                continue
            label(body, name + "    ·    " + dtype, bold=True)
            row = bar(body, "white", 4)
            mode = ttk.Combobox(row, state="readonly", width=10,
                                values=["Keep" if edit else "Default", "Value", "NULL"])
            mode.current(0)
            mode.pack(side="right", padx=6)
            text = tk.StringVar(value="" if value is None else str(value))
            field = ttk.Entry(row, width=38, textvariable=text)
            field.variable = text
            field.pack(side="left")
            text.trace_add("write", lambda *args, m=mode: m.set("Value"))
            fields[name] = field, mode

        def submit():
            changes = {quote(k).replace("%", "%%"): (f.get() if m.get() == "Value" else None)
                       for k, (f, m) in fields.items() if m.get() in ("Value", "NULL")}
            ref = self.ref().replace("%", "%%")
            values = list(changes.values())
            if edit:
                if not changes:
                    raise ValueError("Change a value first.")
                sql = "UPDATE " + ref + " SET " + ", ".join(k + " = %s" for k in changes)
                self.change_row(sql, original, values)
            else:
                sql = "INSERT INTO " + ref + " (" + ", ".join(changes) + ") VALUES ("
                sql += ", ".join(["%s"] * len(values)) + ")"
                self.query(sql, values)
            win.destroy()
            self.browse()

        button(win, "Save row", submit, BLUE, side="bottom", fill="x", pady=8)


if __name__ == "__main__":
    Controller().mainloop()
