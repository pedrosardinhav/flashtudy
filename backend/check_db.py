import sqlite3
p = r'data\\flashstudy.db'
conn = sqlite3.connect(p)
cur = conn.cursor()
try:
    q = cur.execute('SELECT count(*) FROM questions').fetchone()[0]
except Exception as e:
    q = 'ERROR: ' + str(e)
print('questions_count:', q)
try:
    pr = cur.execute('SELECT count(*) FROM progress').fetchone()[0]
except Exception as e:
    pr = 'ERROR: ' + str(e)
print('progress_count:', pr)
conn.close()
