from tkinter import *
import tkinter as tk
from tkinter import messagebox
from tkinter.ttk import Treeview, Style
from PIL import ImageTk, Image
import mysql.connector
import os

# Global variables for connection
conn = None
cursor = None

# simplified identifier check (no regex)
def is_valid_identifier(name: str) -> bool:
    if not name:
        return False
    if name[0].isdigit():
        return False
    # Check for invalid characters 
    for ch in name:
        if not (ch.isalnum() or ch == "_"):
            return False
    return True

# -------------------- Utility Functions --------------------

def try_load_image(path, size=None):
    try:
        if not os.path.exists(path):
            return None
        
        img = Image.open(path)
        if size:
            img = img.resize(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None

def get_selected_db(listbox):
    """Utility to safely retrieve the selected item from a database listbox."""
    sel = listbox.curselection()
    if not sel:
        return None
    return listbox.get(sel[0])

# -------------------- Connection / Main Window Logic --------------------
def connect_and_open_main():
    global conn, cursor
    host = "localhost"
    user = entry_username.get().strip()
    password = entry_password.get().strip()

    if not user:
        messagebox.showerror("Error", "Enter a username.")
        return

    try:
        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            autocommit=False
        )
        cursor = conn.cursor()
        
        # Hide login window and open main window
        login_window.withdraw() 
        main_window()
        
    except mysql.connector.Error as err:
        messagebox.showerror("Connection Error", f"MySQL Error: {err}")
    except Exception as e:
        messagebox.showerror("Error", f"An unexpected error occurred: {e}")

def main_window():
    win = Toplevel(login_window)
    win.title("SQL-GUI Controller")
    win.geometry("900x600")
    win.resizable(False, False)
    win.configure(bg="#0f172a")

    x = login_window.winfo_x()
    y = login_window.winfo_y()
    win.geometry(f"+{x-225}+{y-125}") 

    L1 = Label(win, text="SQL-GUI Controller", font=("Arial", 32, "bold"), fg="White", bg="#0f172a")
    L1.place(x=210, y=40)

    # --- Image Loading (Using user's original paths) ---
    sql_img = try_load_image(r"D:\GUI for SQL\Mysql.jpg", (450, 400))
    select_img = try_load_image(r"D:\GUI for SQL\select.png", (30, 30))
    add_img = try_load_image(r"D:\GUI for SQL\add.png", (30, 30))
    
    if sql_img:
        label = Label(win, image=sql_img, bg="#0f172a")
        label.image = sql_img
        label.place(x=220, y=100)
    else:
        Label(win, text="[MySQL Image Missing]", fg="white", bg="#0f172a").place(x=420, y=250)

    # Database Selection Button
    b1 = Button(win,image=select_img if select_img else None,text=" Select Existing Database",compound=LEFT,bg="#10b981", fg="white",activebackground="#059669", activeforeground="white",relief="flat", bd=0, padx=15, pady=8,font=("Roboto", 12, "bold"),command=lambda: choose_existing(win))
    if select_img:
        b1.image = select_img
    b1.place(x=100, y=470)

    # Database Creation Button
    b2 = Button(win,image=add_img if add_img else None,text=" Create New Database",compound=LEFT,bg="#3b82f6", fg="white",activebackground="#2563eb", activeforeground="white",relief="flat", bd=0, padx=15, pady=8,font=("Roboto", 12, "bold"),command=lambda: create_db(win))
    if add_img:
        b2.image = add_img
    b2.place(x=500, y=470)
    
    # Handle closing the main window by showing the login window again
    def on_main_close():
        win.destroy()
        login_window.deiconify() 
        
    win.protocol("WM_DELETE_WINDOW", on_main_close)

# -------------------- Create DB Window (executes SQL) --------------------
def create_db(parent):
    if conn is None or cursor is None:
        messagebox.showerror("Error", "Not connected. Connect first.")
        return

    new_db_win = Toplevel(parent)
    new_db_win.title("Create Database")
    new_db_win.geometry("380x260")
    new_db_win.resizable(False, False)
    new_db_win.configure(bg="#0f172a")
    new_db_win.transient(parent)

    label2 = Label(new_db_win, text="Create New Database", font=("Arial", 15, "bold"), bg="#0f172a", fg="white")
    label2.place(x=10, y=20)

    label3 = Label(new_db_win, text="Enter Name for your Database", font=("Arial", 10), bg="#0f172a", fg="white")
    label3.place(x=20, y=60)

    db_name_entry = Entry(new_db_win, font=("Arial", 18), bg="#202e50", bd=0, fg="white", insertbackground="white")
    db_name_entry.place(x=20, y=90, width=340)

    def on_create_db():
        name = db_name_entry.get().strip()
        if not name:
            messagebox.showerror("Error", "Database name cannot be empty.")
            return
        if not is_valid_identifier(name):
            messagebox.showerror("Error", "Invalid database name. Use letters, digits, underscore; cannot start with digit.")
            return
        try:
            cursor.execute(f"CREATE DATABASE `{name}`") 
            conn.commit()
            messagebox.showinfo("Success", f"Database '{name}' created.")
            new_db_win.destroy()
        except mysql.connector.Error as err:
            messagebox.showerror("SQL Error", f"{err}")
        except Exception as e:
            messagebox.showerror("Error", f"{e}")

    create_btn = Button(new_db_win, text="Create", font=("Arial", 13, "bold"), bg="#27b66f", fg="White",padx=30, pady=6, relief="flat", bd=0, activebackground="#28d07b", activeforeground="white",command=on_create_db)
    create_btn.place(x=20, y=150)

    cancel_btn = Button(new_db_win, text="Cancel", font=("Arial", 10), bg="#0f172a", fg="grey", bd=0, relief="flat",activebackground="#0f172a", command=new_db_win.destroy)
    cancel_btn.place(x=160, y=220)

# -------------------- Choose Existing DB Window --------------------
def choose_existing(parent):
    if conn is None or cursor is None:
        messagebox.showerror("Error", "Not connected. Connect first.")
        return

    win = Toplevel(parent)
    win.title("Choose Existing Database")
    win.geometry("750x550")
    win.resizable(False, False)
    win.configure(bg="#0f172a")
    win.transient(parent)

    style = Style(win)
    style.theme_use("default")
    style.configure("Treeview.Heading", font=('Arial', 10, 'bold'), background="#334155", foreground="white")
    style.configure("Treeview", background="#1e293b", foreground="white", fieldbackground="#1e293b", rowheight=25)
    style.map("Treeview", background=[('selected', '#3b82f6')])

    title_label = Label(win, text="Select Database & Table", font=("Arial", 20, "bold"), bg="#0f172a", fg="white")
    title_label.pack(pady=20)

    main_container = Frame(win, bg="#0f172a")
    main_container.pack(pady=10, padx=20, fill=BOTH, expand=True)

    # Database column setup
    db_frame = Frame(main_container, bg="#1e293b", relief="flat", bd=0)
    db_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 10))
    db_header = Label(db_frame, text="📁 Select Database", font=("Arial", 13, "bold"), bg="#334155", fg="white", pady=10)
    db_header.pack(fill=X)
    db_scroll_frame = Frame(db_frame, bg="#1e293b")
    db_scroll_frame.pack(fill=BOTH, expand=True, padx=5, pady=5)
    db_scrollbar = Scrollbar(db_scroll_frame, bg="#334155", troughcolor="#1e293b")
    db_scrollbar.pack(side=RIGHT, fill=Y)
    db_listbox = Listbox(db_scroll_frame, bg="#1e293b", fg="white", font=("Arial", 11),selectmode=SINGLE, exportselection=False,selectbackground="#3b82f6", selectforeground="white", bd=0, highlightthickness=0,yscrollcommand=db_scrollbar.set, relief="flat")
    db_listbox.pack(side=LEFT, fill=BOTH, expand=True)
    db_scrollbar.config(command=db_listbox.yview)

    # Table column setup
    table_frame = Frame(main_container, bg="#1e293b", relief="flat", bd=0)
    table_frame.pack(side=LEFT, fill=BOTH, expand=True)
    table_header = Label(table_frame, text="📋 Select Table", font=("Arial", 13, "bold"), bg="#334155", fg="white", pady=10)
    table_header.pack(fill=X)
    table_scroll_frame = Frame(table_frame, bg="#1e293b")
    table_scroll_frame.pack(fill=BOTH, expand=True, padx=5, pady=5)
    table_scrollbar = Scrollbar(table_scroll_frame, bg="#334155", troughcolor="#1e293b")
    table_scrollbar.pack(side=RIGHT, fill=Y)
    table_listbox = Listbox(table_scroll_frame, bg="#1e293b", fg="white", font=("Arial", 11),selectmode=SINGLE, exportselection=False,selectbackground="#10b981", selectforeground="white", bd=0, highlightthickness=0,yscrollcommand=table_scrollbar.set, relief="flat")
    table_listbox.pack(side=LEFT, fill=BOTH, expand=True)
    table_scrollbar.config(command=table_listbox.yview)

    # populate DB listbox from server
    try:
        cursor.execute("SHOW DATABASES")
        dbs = [d[0] for d in cursor.fetchall()]
    except Exception as e:
        messagebox.showerror("Error", f"Failed to fetch databases: {e}")
        dbs = []

    for d in dbs:
        db_listbox.insert(END, d)

    # FIXED: Store selected database more reliably
    class DatabaseContext:
        def __init__(self):
            self.selected_db = None
            self.tables = []
    
    db_context = DatabaseContext()

    # When DB selected -> populate tables
    def on_db_select(event=None):
        sel = db_listbox.curselection()
        if not sel:
            return
        
        selected_db_name = db_listbox.get(sel[0])
        db_context.selected_db = selected_db_name
        
        # Clear table listbox
        table_listbox.delete(0, END)
        db_context.tables = []
        
        try:
            cursor.execute(f"USE `{selected_db_name}`") 
            cursor.execute("SHOW TABLES")
            db_context.tables = [t[0] for t in cursor.fetchall()]
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load tables for '{selected_db_name}': {e}")
        finally:
            if db_context.tables:
                for t in db_context.tables:
                    table_listbox.insert(END, t)
            else:
                table_listbox.insert(END, "--- No Tables Found ---")

    db_listbox.bind("<<ListboxSelect>>", on_db_select)

    # Open selected table in Treeview on double click
    def on_table_open(event=None):
        if not db_context.selected_db:
            messagebox.showerror("Error", "Please select a database first from the left panel.")
            return
        
        table_sel = table_listbox.curselection()
        
        if not table_sel:
            try:
                index = table_listbox.nearest(event.y)
                if index >= 0:
                    table_listbox.selection_clear(0, END)
                    table_listbox.selection_set(index)
                    table_listbox.activate(index)
                    table_sel = (index,)
            except:
                messagebox.showerror("Error", "Please click on a table to open it.")
                return
            
        if not table_sel:
            messagebox.showerror("Error", "Please select a table first.")
            return
        
        table = table_listbox.get(table_sel[0])
        
        if table == "--- No Tables Found ---":
            return

        open_table_view_window(db_context.selected_db, table)

    table_listbox.bind("<Double-Button-1>", on_table_open)
    
    # Button to open table
    def on_open_button_click():
        if not db_context.selected_db:
            messagebox.showerror("Error", "Please select a database first from the left panel.")
            return
            
        table_sel = table_listbox.curselection()
        if not table_sel:
            messagebox.showerror("Error", "Please select a table first from the right panel.")
            return
        
        table = table_listbox.get(table_sel[0])
        
        if table == "--- No Tables Found ---":
            messagebox.showwarning("Warning", "No tables to open in this database.")
            return

        open_table_view_window(db_context.selected_db, table)

    # final buttons
    button_frame = Frame(win, bg="#0f172a")
    button_frame.pack(pady=20)
    
    Button(button_frame, text="Open Table", font=("Arial", 12, "bold"),bg="#10b981", fg="white", padx=20, pady=8, relief="flat", bd=0,activebackground="#059669", activeforeground="white",command=on_open_button_click).pack(side=LEFT, padx=10)
    
    Button(button_frame, text="Create Table", font=("Arial", 12, "bold"),bg="#3b82f6", fg="white", padx=20, pady=8, relief="flat", bd=0,activebackground="#2563eb", activeforeground="white",command=lambda: create_table_window(win, db_context.selected_db)).pack(side=LEFT, padx=10)

    Button(button_frame, text="Cancel", font=("Arial", 12, "bold"), bg="#ef4444", fg="white", padx=20, pady=8,relief="flat", bd=0, activebackground="#dc2626", activeforeground="white", command=win.destroy).pack(side=LEFT, padx=10)


# -------------------- Create Table Window (FIXED) --------------------
def create_table_window(main_window, selected_db_name=None):
    if conn is None or cursor is None:
        messagebox.showerror("Error", "Not connected to MySQL. Connect first.")
        return

    if selected_db_name is None:
        messagebox.showerror("Error", "Please select a database first before creating a table.")
        return

    table_win = Toplevel(main_window)
    table_win.title(f"Create Table in '{selected_db_name}'")
    table_win.geometry("620x680")
    table_win.resizable(False, False)
    table_win.configure(bg="#0f172a")
    table_win.transient(main_window) 

    header_frame = Frame(table_win, bg="#1e293b")
    header_frame.pack(fill=X, pady=(0, 20))

    Label(header_frame, text="Create New Table", font=("Arial", 18, "bold"),bg="#1e293b", fg="white").pack(pady=15)

    Label(header_frame, text=f"Database: {selected_db_name}",font=("Arial", 10), bg="#1e293b", fg="#94a3b8").pack(pady=(0, 10))

    name_frame = Frame(table_win, bg="#0f172a")
    name_frame.pack(padx=30, pady=10, fill=X)

    Label(name_frame, text="Table Name", font=("Arial", 11, "bold"),bg="#0f172a", fg="white").pack(anchor=W, pady=(0, 5))

    table_name_entry = Entry(name_frame, font=("Arial", 13),bg="#1e293b", fg="white", bd=0,width=40, insertbackground="white")
    table_name_entry.pack(fill=X, ipady=8)

    columns_header_frame = Frame(table_win, bg="#0f172a")
    columns_header_frame.pack(anchor=W, padx=30, pady=(15, 5), fill=X)

    Label(columns_header_frame, text="Table Columns", font=("Arial", 11, "bold"),bg="#0f172a", fg="white").pack(side=LEFT)

    container = Frame(table_win, bg="#0f172a")
    container.pack(padx=30, fill=BOTH, expand=True)

    canvas = Canvas(container, bg="#0f172a", height=280, highlightthickness=0)
    scrollbar = Scrollbar(container, orient="vertical", command=canvas.yview,bg="#334155", troughcolor="#0f172a")
    scrollable_frame = Frame(canvas, bg="#0f172a")

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    scrollbar.pack(side=RIGHT, fill=Y)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)

    column_widgets = []
    data_types = ["INT", "VARCHAR(255)", "TEXT", "DATE", "BOOLEAN", "FLOAT"]

    def add_column_field():
        column_frame = Frame(scrollable_frame, bg="#1e293b", relief="flat")
        column_frame.pack(pady=8, fill=X, padx=(0, 40))

        header = Frame(column_frame, bg="#334155")
        header.pack(fill=X)

        Label(header, text=f"Column {len(column_widgets) + 1}",font=("Arial", 9, "bold"), bg="#334155", fg="#cbd5e1").pack(side=LEFT, pady=4)

        def remove_column():
            nonlocal column_widgets
            column_widgets = [w for w in column_widgets if w[0] != column_frame]
            column_frame.destroy()
            for i, widget_tuple in enumerate(column_widgets):
                header_widget = widget_tuple[0].winfo_children()[0]
                label_widget = header_widget.winfo_children()[0]
                label_widget.config(text=f"Column {i + 1}")
            canvas.update_idletasks()
            canvas.config(scrollregion=canvas.bbox("all"))

        Button(header, text="X", font=("Arial", 8, "bold"),bg="#ef4444", fg="white", activebackground="#dc2626",activeforeground="white", relief="flat", bd=0, width=3,command=remove_column).pack(side=RIGHT, padx=5, pady=2)

        input_frame = Frame(column_frame, bg="#1e293b", padx=10, pady=10)
        input_frame.pack(fill=X)

        Label(input_frame, text="Name:", font=("Arial", 10),bg="#1e293b", fg="white").pack(side=LEFT, padx=(0, 5))

        name_entry = Entry(input_frame, font=("Arial", 11),bg="#334155", fg="white", bd=0,insertbackground="white", width=15)
        name_entry.pack(side=LEFT, ipady=5, padx=(0, 20))

        Label(input_frame, text="Type:", font=("Arial", 10),bg="#1e293b", fg="white").pack(side=LEFT, padx=(0, 5))

        data_type_var = StringVar(input_frame)
        data_type_var.set(data_types[0])

        type_menu = OptionMenu(input_frame, data_type_var, *data_types)
        type_menu.config(font=("Arial", 10), bg="#334155", fg="white",
                          activebackground="#475569", bd=0, relief="flat")
        type_menu["menu"].config(bg="#334155", fg="white",
                                 activebackground="#475569", bd=0)
        type_menu.pack(side=LEFT, padx=(0, 20))

        is_pk_var = BooleanVar()
        Checkbutton(input_frame, text="Primary Key", variable=is_pk_var,
                      font=("Arial", 10), bg="#1e293b", fg="white",
                      selectcolor="#1e293b", activebackground="#1e293b",
                      activeforeground="white").pack(side=LEFT)

        column_widgets.append((column_frame, name_entry, data_type_var, is_pk_var))
        canvas.update_idletasks()
        canvas.config(scrollregion=canvas.bbox("all"))

    # default 1 column
    add_column_field()

    Button(table_win, text="+ Add Column", font=("Arial", 10, "bold"),
           bg="#64748b", fg="white", activebackground="#475569",
           activeforeground="white", relief="flat", bd=0,
           command=add_column_field).pack(pady=(10, 20))

    button_frame = Frame(table_win, bg="#0f172a")
    button_frame.pack(pady=10)

    def on_create_table():
        tbl_name = table_name_entry.get().strip()
        if not tbl_name:
            messagebox.showerror("Error", "Table name cannot be empty.")
            return
        if not is_valid_identifier(tbl_name):
            messagebox.showerror("Error", "Invalid table name.")
            return

        cols = []
        pk_cols = []
        for _, name_entry, dtype_var, pk_var in column_widgets:
            col_name = name_entry.get().strip()
            col_type = dtype_var.get().strip()

            if not col_name or not is_valid_identifier(col_name):
                messagebox.showerror("Error", f"Invalid column name: {col_name}")
                return

            # Handle VARCHAR without length
            if col_type.upper().startswith("VARCHAR") and "(" not in col_type:
                col_type = "VARCHAR(255)"

            # Build column definition
            col_def = f"`{col_name}` {col_type}"
            
            # Add NOT NULL for primary keys
            if pk_var.get():
                col_def += " NOT NULL"
                pk_cols.append(col_name)

            cols.append(col_def)

        if not cols:
            messagebox.showerror("Error", "Table must have at least one column.")
            return

        # Build PRIMARY KEY constraint with properly quoted column names
        pk_def = f", PRIMARY KEY ({', '.join(f'`{pk}`' for pk in pk_cols)})" if pk_cols else ""

        create_stmt = f"CREATE TABLE `{tbl_name}` ({', '.join(cols)}{pk_def}) ENGINE=InnoDB;"

        try:
            cursor.execute(f"USE `{selected_db_name}`")
            cursor.execute(create_stmt)
            conn.commit()
            messagebox.showinfo("Success", f"Table '{tbl_name}' created in '{selected_db_name}'.")
            table_win.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Could not create table: {str(e)}\n\nSQL:\n{create_stmt}")

    Button(button_frame, text="Create Table", font=("Arial", 12, "bold"),
           bg="#10b981", fg="white", padx=20, pady=8, relief="flat",
           bd=0, activebackground="#059669", activeforeground="white",
           command=on_create_table).pack(side=LEFT, padx=10)

    Button(button_frame, text="Cancel", font=("Arial", 12, "bold"),
           bg="#ef4444", fg="white", padx=20, pady=8, relief="flat",
           bd=0, activebackground="#dc2626", activeforeground="white",
           command=table_win.destroy).pack(side=LEFT, padx=10)


# -------------------- Table Data View Window --------------------
def open_table_view_window(database, table):
    if conn is None or cursor is None:
        messagebox.showerror("Error", "Not connected.")
        return

    view = Toplevel()
    view.title(f"{database} → {table}")
    view.geometry("800x600")
    view.configure(bg="#0f172a")

    try:
        cursor.execute(f"USE `{database}`")
        cursor.execute(f"SELECT * FROM `{table}`") 
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
    except Exception as e:
        messagebox.showerror("SQL Query Error", f"Failed to retrieve data from table '{table}': {str(e)}")
        view.destroy()
        return

    style = Style(view)
    style.theme_use("default") 
    style.configure("Treeview.Heading", font=('Arial', 10, 'bold'), background="#334155", foreground="white")
    style.configure("Treeview", background="#1e293b", foreground="white", fieldbackground="#1e293b", rowheight=25)
    style.map("Treeview", background=[('selected', '#3b82f6')])

    # Create Treeview and Scrollbars
    table_frame = Frame(view)
    table_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

    # Horizontal Scrollbar
    h_scrollbar = Scrollbar(table_frame, orient="horizontal")
    h_scrollbar.pack(side=BOTTOM, fill=X)
    
    # Vertical Scrollbar
    v_scrollbar = Scrollbar(table_frame, orient="vertical")
    v_scrollbar.pack(side=RIGHT, fill=Y)

    tree = Treeview(table_frame, columns=columns, show='headings',
                    xscrollcommand=h_scrollbar.set,
                    yscrollcommand=v_scrollbar.set)
    tree.pack(fill=BOTH, expand=True)

    h_scrollbar.config(command=tree.xview)
    v_scrollbar.config(command=tree.yview)

    # Set up column headings
    for col in columns:
        tree.heading(col, text=col, anchor=W)
        tree.column(col, width=100, anchor=W) 

    # Insert data rows
    for row in rows:
        tree.insert("", END, values=row)


# -------------------- Main Login Window --------------------
login_window = Tk()
login_window.title("SQL Controller Login")
login_window.geometry("450x350")
login_window.resizable(False, False)
login_window.configure(bg="#0f172a")

label_title = Label(login_window, text="My-SQL Connection", font=("Arial", 22, "bold"), fg="#3b82f6", bg="#0f172a")
label_title.pack(pady=(25, 10))

lbl_user = Label(login_window, text="Username (e.g., root)", font=("Arial", 12, "bold"), fg="#ffffff", bg="#0f172a")
lbl_user.place(x=25, y=110)

entry_username = Entry(login_window, font=("Arial", 15), bg="#1e293b", fg="white", bd=0, insertbackground="white", relief="flat")
entry_username.place(x=25, y=145, width=400)

lbl_pass = Label(login_window, text="Password", font=("Arial", 12, "bold"), fg="#ffffff", bg="#0f172a")
lbl_pass.place(x=25, y=190)
entry_password = Entry(login_window, font=("Arial", 15), bg="#1e293b", fg="white", bd=0, show="*", insertbackground="white", relief="flat")
entry_password.place(x=25, y=225, width=400)

# -------------------- Login CONNECT Button --------------------
connect_btn = Button(login_window, text="CONNECT", font=("Arial", 14, "bold"), bg="#0da270", fg="white",padx=10, pady=5, relief="flat", activebackground="#059669", cursor="hand2",command=connect_and_open_main)
connect_btn.place(x=140, y=270, width=170)

login_window.mainloop()
