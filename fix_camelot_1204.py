# 一次性修复：把库里 key_text 形如「05B major」的 Camelot 码标签解码回正常调性
# 背景：个别文件的调性标签直接写的是 Camelot 码（带前导零，如 05B、09B），
# 提取时被拼成了「05B major」，导致换算不出 Camelot、体检报 no_camelot。
# 本脚本只处理 camelot 为空且 key_text 命中该模式的行，改完打印前后对照。
# 用法：py -3.12 fix_camelot_1204.py（在 dj_library.db 所在文件夹跑）
import re
import sqlite3

CAMELOT_TO_KEY = {
    "1B": "B major", "2B": "F# major", "3B": "Db major", "4B": "Ab major",
    "5B": "Eb major", "6B": "Bb major", "7B": "F major", "8B": "C major",
    "9B": "G major", "10B": "D major", "11B": "A major", "12B": "E major",
    "1A": "Ab minor", "2A": "Eb minor", "3A": "Bb minor", "4A": "F minor",
    "5A": "C minor", "6A": "G minor", "7A": "D minor", "8A": "A minor",
    "9A": "E minor", "10A": "B minor", "11A": "F# minor", "12A": "C# minor",
}
PAT = re.compile(r"^(0?[1-9]|1[0-2])([AB])\s+(major|minor)$", re.IGNORECASE)

con = sqlite3.connect("dj_library.db")
con.row_factory = sqlite3.Row
rows = con.execute("SELECT id, file_name, key_text FROM tracks"
                   " WHERE camelot IS NULL").fetchall()
fixed = 0
for r in rows:
    m = PAT.match((r["key_text"] or "").strip())
    if not m:
        print(f"跳过 id={r['id']}：key_text={r['key_text']!r} 不是 Camelot 码模式，需人工看")
        continue
    code = f"{int(m.group(1))}{m.group(2).upper()}"
    new_key = CAMELOT_TO_KEY[code]
    con.execute("UPDATE tracks SET key_text = ?, camelot = ? WHERE id = ?",
                (new_key, code, r["id"]))
    print(f"修复 id={r['id']} {r['file_name'][:50]}：{r['key_text']} → {new_key} / Camelot {code}")
    fixed += 1
con.commit()
left = con.execute("SELECT COUNT(*) FROM tracks WHERE camelot IS NULL").fetchone()[0]
print(f"共修复 {fixed} 首；库里还剩 {left} 首没有 Camelot。")
con.close()
