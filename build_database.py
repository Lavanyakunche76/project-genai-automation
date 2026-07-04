import sqlite3
import pandas as pd

conn = sqlite3.connect('db/finance.db')
gl = pd.read_csv('data/gl_entries.csv')
bank = pd.read_csv('data/bank_statement.csv')
gl.to_sql('gl_entries', conn, if_exists='replace', index=False)
bank.to_sql('bank_statement', conn, if_exists='replace', index=False)
conn.close()
print("Database built: db/finance.db")
print(f"gl_entries: {len(gl)} rows | bank_statement: {len(bank)} rows")
