# SQL GUI Controller

SQL GUI Controller is a desktop application for working with MySQL databases through a visual interface. It is built with Python and Tkinter, and brings everyday database tasks together with a SQL editor.

## What you can do

- Connect to a MySQL server and browse databases, tables, and views.
- Create databases and tables, add columns, and inspect table structure and indexes.
- Browse, search, and page through table rows. Add, edit, and delete rows.
- Use the Advanced SQL panel to build queries for joins, filters, sorting, grouping, and aggregate functions.
- Create indexes and views, rename tables and columns, copy tables, and perform other schema operations.
- Write and run SQL directly, save or open `.sql` files, and export displayed results to CSV.

The application includes a confirmation prompt for SQL statements that can change data. Editing or deleting a row in a table without a primary key is allowed only when its current values identify exactly one row.

## Requirements

- Python 3.10 or newer
- A running MySQL-compatible server
- Tkinter, usually included with Python
- PyMySQL, installed using the steps below

The application currently uses PyMySQL. SQLite is not supported.

## Install and run

Clone or download this repository, then open a terminal in the project folder.

On Windows, run:

```powershell
py -m pip install -r requirements.txt
py app.py
