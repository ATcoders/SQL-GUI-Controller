SQL GUI Controller
SQL GUI Controller is a desktop application for working with MySQL databases through a visual interface. It is built with Python and Tkinter, and brings everyday database tasks together with a SQL editor.
What you can do
- Connect to a MySQL server and browse databases, tables, and views.
- Create databases and tables, add columns, and inspect table structure and indexes.
- Browse, search, and page through table rows. Add, edit, and delete rows.
- Use the Advanced SQL panel to build queries for joins, filters, sorting, grouping, and aggregate functions.
- Create indexes and views, rename tables and columns, copy tables, and perform other schema operations.
- Write and run SQL directly, save or open .sql files, and export displayed results to CSV.
The application includes a confirmation prompt for SQL statements that can change data. Editing or deleting a row in a table without a primary key is allowed only when its current values identify exactly one row.
Requirements
- Python 3.10 or newer
- A running MySQL-compatible server
- Tkinter, usually included with Python
- PyMySQL, installed using the steps below
The application currently uses PyMySQL. SQLite is not supported.
Install and run
Clone or download this repository, then open a terminal in the project folder.

On Windows, run:
py -m pip install -r requirements.txt
py app.py
On macOS or Linux, run:
python3 -m pip install -r requirements.txt
python3 app.py
Enter your MySQL host, port, username, and password in the connection window. The default port is 3306.
Using the SQL editor
Select a database and table from the left panel. Use the SQL editor for queries, including statements the visual query builder does not cover. Press Ctrl+Enter to run the selected text, or the whole editor when no text is selected. Use F5 to refresh the database and table list.

The Advanced SQL panel creates a query in the editor for you to review before running. Its join and set-operation builder works with two selected tables or columns at a time. The table browser shows up to 100 rows per page, and query results show up to 1,000 rows. Add a LIMIT clause when querying larger tables.
Database changes
The app normally commits database changes immediately. Review queries before running them, and keep a backup of important data. Truncating or dropping database objects can permanently remove data.
Compatibility
The app was tested with MariaDB 11.8 on Linux. MySQL support is intended through PyMySQL, though it has not been tested on every MySQL version or operating system.
