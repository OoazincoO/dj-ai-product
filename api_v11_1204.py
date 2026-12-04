# DJ AI 产品 · 后端 API v1.1（AI 层接入：DeepSeek 解释层，用户自带 Key）
# 启动（开发模式，在项目文件夹里跑）：
#   py -3.12 api_v11_1204.py
# v1.1 新增：① GET/POST /api/settings —— DeepSeek API Key 由用户在软件
# 设置里自己填写，只存本机数据目录 settings.json，读取只回掩码；
# ② POST /api/ai/explain-recommend 推荐 AI 解读；③ POST
# /api/ai/explain-arrange 编排 AI 解说；④ POST /api/ai/parse-command
# 一句话指令解析成编排参数。红线不变：LLM 只做解释与解析，核心打分
# 与编排永远不依赖它；没 Key、断网、接口报错时其余功能照常。
# v1.0 新增：① POST /api/upload —— 网页拖拽/选文件加歌：文件存入数据
# 目录的 uploads 文件夹后分析入库（同名跳过）；② 桌面壳开放
# pick_folder 桥（原生文件夹选择框），前端「添加歌曲」面板在壳里可
# 点选文件夹、在浏览器里可填路径，都走原有增量扫描。新用户空库首启
# 即有完整引导，不再需要碰 /docs。
# v0.9 变更：启动后不再只是后台服务——服务在后台线程跑起，主线程用
# pywebview 开一个独立应用窗口（无浏览器地址栏），关窗即关程序；
# 没装 pywebview 时自动退回 v0.8 的纯服务模式。打包用 --windowed
# 隐藏控制台窗口。网页与接口本身没有任何变化。
# v0.8 变更：数据库路径改为智能定位（见下方 _db_path）：
#   程序与数据分离——安装后程序在 Program Files（不可写），数据库放
#   %LOCALAPPDATA%\DJ-AI\，升级/卸载不丢曲库与歌单；开发模式与脚本运行
#   不受影响（库仍在脚本旁边）；exe 旁边的老库首次启动会自动迁入。
#   环境变量 DJAI_DATA_DIR 可强制指定数据目录。启动时打印实际库路径。
# v0.7 修复（2026-12-04 全链路自测发现）：
#   ① API 现在自建 tracks 表——此前只有 playlists 两张表在初始化里，
#      tracks 靠外部导入脚本建，全新机器/空库一启动就全线报错（开箱即坏）。
#   ② 估算 BPM 为 0 的护栏：stats 的 BPM 区间排除 0；体检把 BPM=0 单列为
#      「未测出」；推荐/编排跳过无有效 BPM 的歌、种子无 BPM 时明确报错。
# v0.6 新增：根地址 / 直接打开网页前端（同目录的 dj_web_1204.html）：
#   曲库浏览/搜歌、点歌看推荐、编排表单、歌单列表与导出、体检摘要，都在一个页面里；
#   /docs 仍可访问（接口文档）。网页文件不在同目录时根地址回退跳 /docs。
# v0.5 新增：POST /api/arrange 编排模式（阶段三第二项）：
#   给起点歌 + 目标时长 + 能量模板，贪心逐首接龙排出整场歌单；
#   每步仍过 BPM 差 ≤6 + Camelot 相容硬门槛，能量按模板曲线在该进度点的目标值打分；
#   可选 save_as 直接存成歌单（mode=arranged），随后可导出 m3u。
#   模板：warmup 低开缓升 / ramp 持续爬升 / peak 高位稳顶、尾段回落。
# v0.4 新增：GET /api/library/check 曲库体检报告（阶段三第一项）：
#   估算调性名单 / 估算 BPM 数 / BPM 异常嫌疑（过低疑半速、过高疑倍速，附建议值）
#   / 重复文件嫌疑（同大小同名外）/ 缺 Camelot / 已知争议清单（Espresso 调性）
# v0.3 新增扫描接口：
#   POST /api/scan {"folder": "C:\\Djmusic\\all"}  后台开始扫描，立即返回
#   GET  /api/scan/status   看进度：状态/总数/已处理/新增/补登路径/未变化/更新/跳过
# 扫描规则（增量）：按文件名对账——
#   库里没有 → 分析入库（新增）；库里有但没存路径 → 只补登路径+指纹，不重分析（补登）；
#   指纹（大小+修改时间）没变 → 跳过分析（未变化）；指纹变了 → 重新分析（更新）。
# 分析逻辑与特征提取 v4 一致：标签优先（mutagen 读 key/bpm），估算兜底，来源如实标注。
# 浏览器打开 http://127.0.0.1:8000/ 会自动跳到 /docs 接口页（v0.1 的小毛病已修）。
# v0.2 新增歌单接口（需求文档 §8）：
#   POST   /api/playlists                 建歌单 {"name": "...", "mode": "manual"}
#   GET    /api/playlists                 歌单列表（含每单曲目数）
#   GET    /api/playlists/{id}            歌单详情（按顺序带完整曲目信息）
#   POST   /api/playlists/{id}/items      加一首 {"track_id": 1}（自动排到末尾）
#   DELETE /api/playlists/{id}/items/{track_id}   从歌单移除一首（后面的自动补位）
#   DELETE /api/playlists/{id}            删歌单（只删歌单，不动曲库）
#   GET    /api/playlists/{id}/export     导出 m3u（本阶段文件名版，见已知简化）
# 已知简化：曲库目前只有文件名没有完整路径，导出的 m3u 先写文件名；
# 等产品版扫描器把 path 入库后，导出自动就是完整路径（导出代码读的就是 path 优先）。
import os
import sqlite3
from datetime import datetime
from typing import Optional

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse, RedirectResponse
from pydantic import BaseModel

def _db_path():
    """定位曲库数据库（v0.8 数据目录分离）：
    1) 环境变量 DJAI_DATA_DIR 指定了就用它；
    2) 程序旁边有现成数据库 → 用它（开发模式与免安装版的老习惯）；
    3) 打包成 exe 且旁边没库 → %LOCALAPPDATA%\\DJ-AI\\dj_library.db
       （安装目录不可写、且升级卸载要保住数据）；旁边若有库文件，
       首次启动时自动复制一份过去完成迁移；
    4) 开发模式没现成库 → 就建在脚本旁边。
    """
    import os
    import shutil
    import sys
    from pathlib import Path

    frozen = getattr(sys, "frozen", False)
    here = Path(sys.executable).parent if frozen else \
        Path(os.path.dirname(os.path.abspath(__file__)))
    env_dir = os.environ.get("DJAI_DATA_DIR")
    if env_dir:
        d = Path(env_dir)
        d.mkdir(parents=True, exist_ok=True)
        return str(d / "dj_library.db")
    beside = here / "dj_library.db"
    if not frozen:
        return str(beside)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    data_dir = Path(base) / "DJ-AI"
    data_dir.mkdir(parents=True, exist_ok=True)
    target = data_dir / "dj_library.db"
    if beside.exists() and not target.exists():
        try:
            shutil.copyfile(beside, target)  # 免安装版老库一次性迁入数据目录
        except OSError:
            return str(beside)
    return str(target)


DB = _db_path()
app = FastAPI(title="DJ AI 产品 API", version="1.1")

# 拖拽/选文件加歌时，文件落在数据库同目录的 uploads 里（数据目录内，卸载不丢）
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(DB)), "uploads")

PLAYLIST_SCHEMA = """
CREATE TABLE IF NOT EXISTS playlists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    mode TEXT DEFAULT 'manual',
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS playlist_items (
    playlist_id INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY (playlist_id, track_id)
);
"""


TRACKS_SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name   TEXT UNIQUE NOT NULL,
    path        TEXT,
    duration_s  REAL,
    bpm         REAL,
    bpm_source  TEXT,
    key_text    TEXT,
    key_source  TEXT,
    camelot     TEXT,
    energy      REAL,
    imported_at TEXT,
    file_size   INTEGER,
    mtime       REAL
);
"""


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(PLAYLIST_SCHEMA)
    # v0.7：tracks 表也由 API 自建（此前靠外部导入脚本，全新环境开箱即坏）
    con.executescript(TRACKS_SCHEMA)
    cols = [r[1] for r in con.execute("PRAGMA table_info(tracks)")]
    for col, typ in (("file_size", "INTEGER"), ("mtime", "REAL")):
        if col not in cols:  # 老库缺列时补上
            con.execute(f"ALTER TABLE tracks ADD COLUMN {col} {typ}")
    con.commit()
    return con


def rows(sql, params=()):
    con = db()
    try:
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def camelot_rel(a, b):
    if a is None or b is None:
        return None
    if a == b:
        return "same"
    na, la, nb, lb = int(a[:-1]), a[-1], int(b[:-1]), b[-1]
    if na == nb:
        return "relative"
    if la == lb and (na - nb) % 12 in (1, 11):
        return "adjacent"
    return None


REL_CN = {"same": "同码（同调）", "relative": "相对大小调", "adjacent": "相邻调"}


@app.get("/", include_in_schema=False)
def root():
    from fastapi.responses import FileResponse
    web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dj_web_1204.html")
    if os.path.exists(web):
        return FileResponse(web, media_type="text/html")
    return RedirectResponse("/docs")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/stats")
def stats():
    r = rows("SELECT COUNT(*) AS total,"
             " SUM(key_source='tag') AS tag_keys,"
             " MIN(CASE WHEN bpm > 0 THEN bpm END) AS bpm_min,"
             " MAX(CASE WHEN bpm > 0 THEN bpm END) AS bpm_max FROM tracks")[0]
    total = r["total"] or 0
    return {"total": total,
            "tag_key_count": r["tag_keys"] or 0,
            "tag_key_coverage": round((r["tag_keys"] or 0) / total, 4) if total else 0,
            "bpm_min": r["bpm_min"], "bpm_max": r["bpm_max"]}


@app.get("/api/tracks")
def list_tracks(q: Optional[str] = None,
                bpm_min: Optional[float] = None,
                bpm_max: Optional[float] = None,
                camelot: Optional[str] = None,
                key_source: Optional[str] = None,
                limit: int = Query(50, ge=1, le=500)):
    sql = "SELECT * FROM tracks WHERE 1=1"
    params = []
    if q:
        sql += " AND file_name LIKE ?"
        params.append(f"%{q}%")
    if bpm_min is not None:
        sql += " AND bpm >= ?"
        params.append(bpm_min)
    if bpm_max is not None:
        sql += " AND bpm <= ?"
        params.append(bpm_max)
    if camelot:
        sql += " AND camelot = ?"
        params.append(camelot)
    if key_source:
        sql += " AND key_source = ?"
        params.append(key_source)
    sql += " ORDER BY file_name LIMIT ?"
    params.append(limit)
    return {"items": rows(sql, params)}


@app.get("/api/tracks/{track_id}")
def get_track(track_id: int):
    found = rows("SELECT * FROM tracks WHERE id = ?", (track_id,))
    if not found:
        raise HTTPException(404, "曲目不存在")
    return found[0]


@app.get("/api/recommend")
def recommend(song: str, top: int = Query(3, ge=1, le=10)):
    tracks = rows("SELECT * FROM tracks")
    hits = [t for t in tracks if song.lower() in t["file_name"].lower()]
    if not hits:
        raise HTTPException(404, f"曲库里没有歌名包含「{song}」的歌")
    cur = hits[0]
    if not cur["bpm"]:
        raise HTTPException(400, "种子歌没有有效的 BPM（未测出），先在体检里处理它")
    out = []
    for t in tracks:
        if t["id"] == cur["id"] or not t["bpm"]:
            continue
        bpm_diff = abs(t["bpm"] - cur["bpm"])
        if bpm_diff > 6:
            continue
        rel = camelot_rel(cur["camelot"], t["camelot"])
        if rel is None:
            continue
        energy_diff = abs(t["energy"] - cur["energy"])
        score = 100 - bpm_diff * 6 - energy_diff * 120 + (35 if rel == "same" else 25)
        low_conf = t["key_source"] != "tag"
        if low_conf:
            score -= 10
        out.append({"track": t, "bpm_diff": round(bpm_diff, 1),
                    "camelot_relation": REL_CN[rel],
                    "energy_diff": round(energy_diff, 3),
                    "low_confidence": low_conf,
                    "score": round(score, 1)})
    out.sort(key=lambda x: -x["score"])
    return {"current": cur, "candidates": out[:top]}


# ---------------- 歌单（v0.2 新增） ----------------

class PlaylistIn(BaseModel):
    name: str
    mode: str = "manual"


class ItemIn(BaseModel):
    track_id: int


def playlist_or_404(con, playlist_id):
    found = con.execute("SELECT * FROM playlists WHERE id = ?",
                        (playlist_id,)).fetchone()
    if not found:
        raise HTTPException(404, "歌单不存在")
    return dict(found)


@app.post("/api/playlists")
def create_playlist(body: PlaylistIn):
    con = db()
    try:
        cur = con.execute(
            "INSERT INTO playlists (name, mode, created_at) VALUES (?, ?, ?)",
            (body.name, body.mode, datetime.now().isoformat(timespec="seconds")))
        con.commit()
        return playlist_or_404(con, cur.lastrowid)
    finally:
        con.close()


@app.get("/api/playlists")
def list_playlists():
    return {"items": rows(
        "SELECT p.*, COUNT(i.track_id) AS track_count FROM playlists p"
        " LEFT JOIN playlist_items i ON i.playlist_id = p.id"
        " GROUP BY p.id ORDER BY p.id")}


@app.get("/api/playlists/{playlist_id}")
def get_playlist(playlist_id: int):
    con = db()
    try:
        pl = playlist_or_404(con, playlist_id)
        items = [dict(r) for r in con.execute(
            "SELECT i.position, t.* FROM playlist_items i"
            " JOIN tracks t ON t.id = i.track_id"
            " WHERE i.playlist_id = ? ORDER BY i.position", (playlist_id,))]
        pl["items"] = items
        return pl
    finally:
        con.close()


@app.post("/api/playlists/{playlist_id}/items")
def add_item(playlist_id: int, body: ItemIn):
    con = db()
    try:
        playlist_or_404(con, playlist_id)
        if not con.execute("SELECT 1 FROM tracks WHERE id = ?",
                           (body.track_id,)).fetchone():
            raise HTTPException(404, "曲目不存在")
        if con.execute("SELECT 1 FROM playlist_items"
                       " WHERE playlist_id = ? AND track_id = ?",
                       (playlist_id, body.track_id)).fetchone():
            raise HTTPException(400, "这首歌已经在歌单里了")
        pos = con.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM playlist_items"
            " WHERE playlist_id = ?", (playlist_id,)).fetchone()[0]
        con.execute("INSERT INTO playlist_items (playlist_id, track_id, position)"
                    " VALUES (?, ?, ?)", (playlist_id, body.track_id, pos))
        con.commit()
        return {"ok": True, "position": pos}
    finally:
        con.close()


@app.delete("/api/playlists/{playlist_id}/items/{track_id}")
def remove_item(playlist_id: int, track_id: int):
    con = db()
    try:
        playlist_or_404(con, playlist_id)
        row = con.execute("SELECT position FROM playlist_items"
                          " WHERE playlist_id = ? AND track_id = ?",
                          (playlist_id, track_id)).fetchone()
        if not row:
            raise HTTPException(404, "这首歌不在歌单里")
        con.execute("DELETE FROM playlist_items"
                    " WHERE playlist_id = ? AND track_id = ?",
                    (playlist_id, track_id))
        con.execute("UPDATE playlist_items SET position = position - 1"
                    " WHERE playlist_id = ? AND position > ?",
                    (playlist_id, row[0]))
        con.commit()
        return {"ok": True}
    finally:
        con.close()


@app.delete("/api/playlists/{playlist_id}")
def delete_playlist(playlist_id: int):
    con = db()
    try:
        playlist_or_404(con, playlist_id)
        con.execute("DELETE FROM playlist_items WHERE playlist_id = ?",
                    (playlist_id,))
        con.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
        con.commit()
        return {"ok": True}
    finally:
        con.close()


@app.get("/api/playlists/{playlist_id}/export")
def export_playlist(playlist_id: int):
    con = db()
    try:
        pl = playlist_or_404(con, playlist_id)
        items = [dict(r) for r in con.execute(
            "SELECT t.* FROM playlist_items i JOIN tracks t ON t.id = i.track_id"
            " WHERE i.playlist_id = ? ORDER BY i.position", (playlist_id,))]
    finally:
        con.close()
    lines = ["#EXTM3U"]
    for t in items:
        secs = int(t["duration_s"] or 0)
        lines.append(f"#EXTINF:{secs},{t['file_name']}")
        lines.append(t["path"] or t["file_name"])
    return PlainTextResponse("\n".join(lines) + "\n",
                             media_type="audio/x-mpegurl",
                             headers={"Content-Disposition":
                                      f'attachment; filename="playlist-{pl["id"]}.m3u"'})


# ---------------- 扫描接入（v0.3 新增） ----------------
import os
import threading

AUDIO_EXTS = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}
FLAT2SHARP = {"Bb": "A#", "Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#"}
CAMELOT_MAJOR = {"B": "1B", "F#": "2B", "C#": "3B", "G#": "4B", "D#": "5B",
                 "A#": "6B", "F": "7B", "C": "8B", "G": "9B", "D": "10B",
                 "A": "11B", "E": "12B"}
CAMELOT_MINOR = {"G#": "1A", "D#": "2A", "A#": "3A", "F": "4A", "C": "5A",
                 "G": "6A", "D": "7A", "A": "8A", "E": "9A", "B": "10A",
                 "F#": "11A", "C#": "12A"}


def camelot(key_text):
    try:
        root, mode = (key_text or "").strip().split()
    except ValueError:
        return None
    root = FLAT2SHARP.get(root, root)
    return (CAMELOT_MINOR if mode == "minor" else CAMELOT_MAJOR).get(root)
scan_state = {"status": "idle", "folder": None, "total": 0, "done": 0,
              "added": 0, "linked": 0, "unchanged": 0, "updated": 0,
              "skipped": 0, "current": None, "message": None}
scan_lock = threading.Lock()

KEY_ALIASES = {
    "c major": "C major", "g major": "G major", "d major": "D major",
    "a major": "A major", "e major": "E major", "b major": "B major",
    "f major": "F major", "bb major": "Bb major", "eb major": "Eb major",
    "ab major": "Ab major", "db major": "Db major", "gb major": "Gb major",
    "f# major": "F# major", "c# major": "C# major",
    "a minor": "A minor", "e minor": "E minor", "b minor": "B minor",
    "f# minor": "F# minor", "c# minor": "C# minor", "g# minor": "G# minor",
    "d minor": "D minor", "g minor": "G minor", "c minor": "C minor",
    "f minor": "F minor", "bb minor": "Bb minor", "eb minor": "Eb minor",
}
MINOR_SHORT = {"am": "A minor", "bm": "B minor", "cm": "C minor",
               "dm": "D minor", "em": "E minor", "fm": "F minor",
               "gm": "G minor", "bbm": "Bb minor", "ebm": "Eb minor",
               "f#m": "F# minor", "c#m": "C# minor", "g#m": "G# minor"}


CAMELOT_TO_KEY = {
    "1B": "B major", "2B": "F# major", "3B": "Db major", "4B": "Ab major",
    "5B": "Eb major", "6B": "Bb major", "7B": "F major", "8B": "C major",
    "9B": "G major", "10B": "D major", "11B": "A major", "12B": "E major",
    "1A": "Ab minor", "2A": "Eb minor", "3A": "Bb minor", "4A": "F minor",
    "5A": "C minor", "6A": "G minor", "7A": "D minor", "8A": "A minor",
    "9A": "E minor", "10A": "B minor", "11A": "F# minor", "12A": "C# minor",
}


def norm_key(raw):
    if not raw:
        return None
    s = str(raw).strip()
    import re
    m = re.fullmatch(r"(0?[1-9]|1[0-2])([ABab])", s)
    if m:  # 标签直接写 Camelot 码（如 05B、9A）→ 解码成标准调性名
        return CAMELOT_TO_KEY[f"{int(m.group(1))}{m.group(2).upper()}"]
    low = s.lower()
    if low in MINOR_SHORT:
        return MINOR_SHORT[low]
    if low in KEY_ALIASES:
        return KEY_ALIASES[low]
    if low.endswith("m") and len(low) <= 4 and not low.endswith("major"):
        cand = MINOR_SHORT.get(low)
        if cand:
            return cand
    if len(s) <= 3 and s[-1].isalpha() and s[-1] not in "mM":
        cand = KEY_ALIASES.get(low + " major")
        if cand:
            return cand
    parts = s.replace("min", "minor").replace("maj", "major").split()
    if len(parts) == 2:
        return KEY_ALIASES.get((parts[0] + " " + parts[1]).lower())
    return None


def read_tags(path):
    try:
        import mutagen
        audio = mutagen.File(path, easy=False)
        if audio is None or not getattr(audio, "tags", None):
            return None, None
        tags = {str(k).lower(): v for k, v in audio.tags.items()}

        def first(*names):
            for n in names:
                for k, v in tags.items():
                    if n in k:
                        vals = v if isinstance(v, list) else [v]
                        for item in vals:
                            text = getattr(item, "text", None)
                            if text:
                                return str(text[0])
                            return str(item)
            return None

        bpm_raw = first("bpm", "tbpm")
        bpm = None
        if bpm_raw:
            try:
                bpm = float(str(bpm_raw).split()[0])
            except ValueError:
                bpm = None
        return norm_key(first("key", "tkey", "initialkey")), bpm
    except Exception:
        return None, None


def estimate_key(y, sr):
    import numpy as np
    import librosa
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    prof = chroma.mean(axis=1)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    best, best_score = None, -2.0
    for mode, template in (("major", major), ("minor", minor)):
        for shift in range(12):
            t = np.roll(template, shift)
            score = float(np.corrcoef(prof, t)[0, 1])
            if score > best_score:
                best_score = score
                root = names[shift].replace("A#", "Bb").replace("D#", "Eb") \
                                   .replace("G#", "Ab").replace("C#", "Db")
                best = f"{root} {mode}"
    return best


def analyze_file(path):
    import numpy as np
    import librosa
    tag_key, tag_bpm = read_tags(path)
    y, sr = librosa.load(path, mono=True)
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    est_bpm = round(float(np.asarray(tempo).reshape(-1)[0]), 1)
    energy = round(float(np.sqrt(np.mean(y ** 2))), 4)
    if tag_bpm:
        bpm, bpm_source = round(float(tag_bpm), 1), "tag"
    else:
        bpm, bpm_source = est_bpm, "estimate"
    if tag_key:
        key_text, key_source = tag_key, "tag"
    else:
        key_text, key_source = estimate_key(y, sr), "estimate"
    return duration, bpm, bpm_source, key_text, key_source, energy


def run_scan(folder):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cols = [r[1] for r in con.execute("PRAGMA table_info(tracks)")]
    for col, typ in (("file_size", "INTEGER"), ("mtime", "REAL")):
        if col not in cols:
            con.execute(f"ALTER TABLE tracks ADD COLUMN {col} {typ}")
    con.commit()
    try:
        files = []
        for root, _dirs, names in os.walk(folder):
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() in AUDIO_EXTS:
                    files.append(os.path.join(root, n))
        with scan_lock:
            scan_state.update(total=len(files), done=0, added=0, linked=0,
                              unchanged=0, updated=0, skipped=0)
        for path in files:
            name = os.path.basename(path)
            with scan_lock:
                scan_state["current"] = name
            try:
                st = os.stat(path)
                row = con.execute("SELECT * FROM tracks WHERE file_name = ?",
                                  (name,)).fetchone()
                if row and row["path"] and row["file_size"] == st.st_size \
                        and row["mtime"] and abs(row["mtime"] - st.st_mtime) < 0.001:
                    kind = "unchanged"
                elif row and not row["path"]:
                    con.execute("UPDATE tracks SET path = ?, file_size = ?, mtime = ?"
                                " WHERE id = ?",
                                (path, st.st_size, st.st_mtime, row["id"]))
                    con.commit()
                    kind = "linked"
                else:
                    dur, bpm, bs, key_text, ks, energy = analyze_file(path)
                    if row:
                        con.execute(
                            "UPDATE tracks SET path=?, file_size=?, mtime=?, duration_s=?,"
                            " bpm=?, bpm_source=?, key_text=?, key_source=?, camelot=?,"
                            " energy=?, imported_at=? WHERE id=?",
                            (path, st.st_size, st.st_mtime, round(dur, 1), bpm, bs,
                             key_text, ks, camelot(key_text), energy,
                             datetime.now().isoformat(timespec="seconds"), row["id"]))
                        kind = "updated"
                    else:
                        con.execute(
                            "INSERT INTO tracks (file_name, path, file_size, mtime,"
                            " duration_s, bpm, bpm_source, key_text, key_source, camelot,"
                            " energy, imported_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                            (name, path, st.st_size, st.st_mtime, round(dur, 1), bpm, bs,
                             key_text, ks, camelot(key_text), energy,
                             datetime.now().isoformat(timespec="seconds")))
                        kind = "added"
                    con.commit()
            except Exception:
                kind = "skipped"
            with scan_lock:
                scan_state["done"] += 1
                scan_state[kind] += 1
        with scan_lock:
            scan_state.update(status="done", current=None,
                              message=f"扫描完成：共 {scan_state['total']} 首")
    except Exception as exc:  # 文件夹不存在等
        with scan_lock:
            scan_state.update(status="error", message=str(exc))
    finally:
        con.close()


class ScanIn(BaseModel):
    folder: str


@app.post("/api/scan")
def start_scan(body: ScanIn):
    if not os.path.isdir(body.folder):
        raise HTTPException(400, f"文件夹不存在：{body.folder}")
    with scan_lock:
        if scan_state["status"] == "running":
            raise HTTPException(400, "已有扫描在进行中，等它跑完")
        scan_state.update(status="running", folder=body.folder, message=None)
    threading.Thread(target=run_scan, args=(body.folder,), daemon=True).start()
    return {"ok": True, "message": "扫描已开始，用 GET /api/scan/status 看进度"}


@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)):
    """拖拽/选文件加歌（v1.0）：文件存入数据目录 uploads 后分析入库；
    同名歌已在库里则跳过（文件仍保留在 uploads 中）。"""
    import shutil

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    results = []
    con = db()
    try:
        for f in files:
            name = os.path.basename(f.filename or "")
            ext = os.path.splitext(name)[1].lower()
            if not name or ext not in AUDIO_EXTS:
                results.append({"file_name": name, "status": "skipped",
                                "reason": "不是支持的音频格式"})
                continue
            dest = os.path.join(UPLOAD_DIR, name)
            with open(dest, "wb") as out:
                shutil.copyfileobj(f.file, out)
            row = con.execute("SELECT id FROM tracks WHERE file_name = ?",
                              (name,)).fetchone()
            if row:
                results.append({"file_name": name, "status": "exists",
                                "reason": "曲库里已有同名歌曲"})
                continue
            try:
                dur, bpm, bs, key_text, ks, energy = analyze_file(dest)
                st = os.stat(dest)
                con.execute(
                    "INSERT INTO tracks (file_name, path, file_size, mtime,"
                    " duration_s, bpm, bpm_source, key_text, key_source, camelot,"
                    " energy, imported_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (name, dest, st.st_size, st.st_mtime, round(dur, 1), bpm, bs,
                     key_text, ks, camelot(key_text), energy,
                     datetime.now().isoformat(timespec="seconds")))
                con.commit()
                results.append({"file_name": name, "status": "added"})
            except Exception:
                results.append({"file_name": name, "status": "failed",
                                "reason": "音频分析失败"})
    finally:
        con.close()
    return {"results": results,
            "added": sum(1 for r in results if r["status"] == "added")}


@app.get("/api/scan/status")
def scan_status():
    with scan_lock:
        return dict(scan_state)


# ---------------- 曲库体检（v0.4 新增，阶段三） ----------------

@app.get("/api/library/check")
def library_check():
    tracks = rows("SELECT * FROM tracks ORDER BY file_name")
    total = len(tracks)

    est_key = [{"id": t["id"], "file_name": t["file_name"], "key_text": t["key_text"]}
               for t in tracks if t["key_source"] != "tag"]
    est_bpm_count = sum(1 for t in tracks if t["bpm_source"] != "tag")

    bpm_suspects = []
    for t in tracks:
        bpm = t["bpm"] or 0
        if bpm <= 0:
            bpm_suspects.append({"id": t["id"], "file_name": t["file_name"],
                                 "bpm": bpm, "bpm_source": t["bpm_source"],
                                 "suspect": "BPM 未测出（估算失败，需人工补或重扫）",
                                 "suggested_bpm": None})
        elif bpm < 90:
            bpm_suspects.append({"id": t["id"], "file_name": t["file_name"],
                                 "bpm": bpm, "bpm_source": t["bpm_source"],
                                 "suspect": "疑似半速（测成了真实速度的一半）",
                                 "suggested_bpm": round(bpm * 2, 1)})
        elif bpm > 150:
            bpm_suspects.append({"id": t["id"], "file_name": t["file_name"],
                                 "bpm": bpm, "bpm_source": t["bpm_source"],
                                 "suspect": "疑似倍速（测成了真实速度的两倍）",
                                 "suggested_bpm": round(bpm / 2, 1)})

    by_size = {}
    for t in tracks:
        if t.get("file_size"):
            by_size.setdefault(t["file_size"], []).append(t["file_name"])
    dup_suspects = [names for names in by_size.values() if len(names) > 1]

    no_camelot = [t["file_name"] for t in tracks if not t["camelot"]]
    no_path = [t["file_name"] for t in tracks if not t["path"]]

    disputes = []
    for t in tracks:
        if "espresso" in t["file_name"].lower() and t["key_text"] == "G major":
            disputes.append({
                "file_name": t["file_name"], "issue": "调性争议（需求文档 Q1）",
                "detail": "文件标签写 G 大调，此前 Beatport 记录为 C 大调，"
                          "两者必有一错，待人工听辨或查权威源确认后人工修正"})

    return {
        "total": total,
        "summary": {
            "estimate_key_count": len(est_key),
            "estimate_bpm_count": est_bpm_count,
            "bpm_suspect_count": len(bpm_suspects),
            "duplicate_suspect_groups": len(dup_suspects),
            "no_camelot_count": len(no_camelot),
            "no_path_count": len(no_path),
            "dispute_count": len(disputes),
        },
        "estimate_key_tracks": est_key,
        "bpm_suspects": bpm_suspects,
        "duplicate_suspects": dup_suspects,
        "no_camelot_tracks": no_camelot,
        "no_path_tracks": no_path,
        "known_disputes": disputes,
    }


# ---------------- 编排模式（v0.5 新增，阶段三） ----------------

class ArrangeIn(BaseModel):
    start: str                 # 起点歌名的一部分，如 Cold Heart
    minutes: float = 30        # 目标总时长（分钟）
    template: str = "ramp"     # warmup / ramp / peak
    save_as: Optional[str] = None   # 填了就把结果存成这个名字的歌单


def target_energy(template, p, start_e, peak_e, mid_e):
    if template == "warmup":
        return start_e + (mid_e - start_e) * p
    if template == "peak":
        return peak_e if p < 0.8 else peak_e - (peak_e - mid_e) * (p - 0.8) / 0.2
    return start_e + (peak_e - start_e) * p  # ramp


@app.post("/api/arrange")
def arrange(body: ArrangeIn):
    if body.template not in ("warmup", "ramp", "peak"):
        raise HTTPException(400, "template 只能是 warmup / ramp / peak")
    tracks = rows("SELECT * FROM tracks")
    hits = [t for t in tracks if body.start.lower() in t["file_name"].lower()]
    if not hits:
        raise HTTPException(404, f"曲库里没有歌名包含「{body.start}」的歌")
    energies = sorted(t["energy"] for t in tracks if t["energy"] is not None)
    peak_e = energies[int(len(energies) * 0.9)] if energies else 0.4
    mid_e = energies[len(energies) // 2] if energies else 0.3

    cur = hits[0]
    if not cur["bpm"]:
        raise HTTPException(400, "起始歌没有有效的 BPM（未测出），先在体检里处理它")
    used = {cur["id"]}
    chain = [{"position": 1, "track": cur, "reason": "起点",
              "target_energy": None}]
    total_s = cur["duration_s"] or 0
    target_s = body.minutes * 60

    while total_s < target_s:
        p = min(total_s / target_s, 1.0) if target_s else 1.0
        tgt = target_energy(body.template, p, chain[0]["track"]["energy"],
                            peak_e, mid_e)
        best = None
        for t in tracks:
            if t["id"] in used or not t["bpm"]:
                continue
            bpm_diff = abs(t["bpm"] - cur["bpm"])
            if bpm_diff > 6:
                continue
            rel = camelot_rel(cur["camelot"], t["camelot"])
            if rel is None:
                continue
            e_gap = abs(t["energy"] - tgt)
            score = 100 - bpm_diff * 6 - e_gap * 120 + (35 if rel == "same" else 25)
            if t["key_source"] != "tag":
                score -= 10
            if best is None or score > best[0]:
                best = (score, bpm_diff, rel, e_gap, t)
        if best is None:
            break
        score, bpm_diff, rel, e_gap, nxt = best
        used.add(nxt["id"])
        total_s += nxt["duration_s"] or 0
        chain.append({
            "position": len(chain) + 1, "track": nxt,
            "reason": f"BPM 差 {bpm_diff:.1f}；{REL_CN[rel]}；"
                      f"能量 {nxt['energy']:.3f}（该段目标 {tgt:.3f}，差 {e_gap:.3f}）；"
                      f"总分 {score:.1f}",
            "target_energy": round(tgt, 3)})
        cur = nxt

    result = {"template": body.template,
              "target_minutes": body.minutes,
              "actual_minutes": round(total_s / 60, 1),
              "track_count": len(chain),
              "complete": total_s >= target_s,
              "chain": chain}

    if body.save_as:
        con = db()
        try:
            cur2 = con.execute(
                "INSERT INTO playlists (name, mode, created_at) VALUES (?, 'arranged', ?)",
                (body.save_as, datetime.now().isoformat(timespec="seconds")))
            pid = cur2.lastrowid
            for item in chain:
                con.execute("INSERT INTO playlist_items (playlist_id, track_id, position)"
                            " VALUES (?, ?, ?)",
                            (pid, item["track"]["id"], item["position"]))
            con.commit()
            result["saved_playlist_id"] = pid
        finally:
            con.close()
    return result


# ---------------- AI 层（v1.1 新增）：DeepSeek 自然语言解释层 ----------------
# 红线（需求文档口径）：LLM 只做解释与指令解析，核心打分/编排永远不依赖
# 它；没有 Key、断网、接口报错时，产品其余功能照常。Key 由用户在软件
# 设置里自己填写，只存本机数据目录的 settings.json，只发往 DeepSeek。

import json as _json
import urllib.error as _urlerr
import urllib.request as _urlreq
from pathlib import Path as _Path

DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODELS = ("deepseek-chat", "deepseek-reasoner")


def _settings_path():
    return _Path(DB).parent / "settings.json"


def _load_settings():
    try:
        return _json.loads(_settings_path().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_settings(data):
    p = _settings_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_json.dumps(data, ensure_ascii=False, indent=2),
                 encoding="utf-8")


def _deepseek_key():
    return (_load_settings().get("deepseek_api_key") or "").strip()


def _deepseek_model():
    return _load_settings().get("deepseek_model") or "deepseek-chat"


class SettingsIn(BaseModel):
    deepseek_api_key: Optional[str] = None   # 传空串 = 清除已存的 Key
    deepseek_model: Optional[str] = None


@app.get("/api/settings")
def get_settings():
    key = _deepseek_key()
    return {"deepseek_has_key": bool(key),
            "deepseek_key_hint": ("…" + key[-4:]) if len(key) >= 4 else "",
            "deepseek_model": _deepseek_model()}


@app.post("/api/settings")
def save_settings(body: SettingsIn):
    s = _load_settings()
    if body.deepseek_api_key is not None:
        s["deepseek_api_key"] = body.deepseek_api_key.strip()
    if body.deepseek_model:
        if body.deepseek_model not in DEEPSEEK_MODELS:
            raise HTTPException(400, "model 只能是 deepseek-chat / deepseek-reasoner")
        s["deepseek_model"] = body.deepseek_model
    _save_settings(s)
    return get_settings()


def _deepseek_chat(messages, max_tokens=900):
    """调 DeepSeek 对话接口；任何失败都转成一句人话错误，绝不拖垮主流程。"""
    key = _deepseek_key()
    if not key:
        raise HTTPException(
            400, "还没有填 DeepSeek API Key：到「设置」里填上你自己的 Key 就能用 AI 功能")
    payload = _json.dumps({"model": _deepseek_model(), "messages": messages,
                           "max_tokens": max_tokens,
                           "temperature": 0.7}).encode("utf-8")
    req = _urlreq.Request(DEEPSEEK_URL, data=payload, method="POST",
                          headers={"Content-Type": "application/json",
                                   "Authorization": f"Bearer {key}"})
    try:
        with _urlreq.urlopen(req, timeout=60) as resp:
            data = _json.loads(resp.read().decode("utf-8"))
    except _urlerr.HTTPError as e:
        if e.code in (401, 403):
            raise HTTPException(
                502, "DeepSeek 拒绝了这个 Key（401/403）：检查 Key 是否正确、账户是否有余额")
        raise HTTPException(502, f"DeepSeek 接口返回 {e.code}，稍后再试")
    except Exception:
        raise HTTPException(502, "连不上 DeepSeek：检查网络后再试（其余功能不受影响）")
    try:
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        raise HTTPException(502, "DeepSeek 返回格式异常，稍后再试")


def _track_line(t):
    base = (f"{t['file_name']}｜BPM {t['bpm']}｜{t['key_text'] or '?'}"
            f"（Camelot {t['camelot'] or '?'}）")
    if t["energy"] is not None:
        base += f"｜能量 {t['energy']:.3f}"
    return base


class ExplainRecommendIn(BaseModel):
    song: str
    top: int = 5


@app.post("/api/ai/explain-recommend")
def explain_recommend(body: ExplainRecommendIn):
    """推荐 AI 解读：把引擎的硬数据喂给 LLM，让它用人话讲清为什么这样接。"""
    rec = recommend(body.song, top=max(1, min(body.top, 10)))
    lines = [f"当前种子歌：{_track_line(rec['current'])}",
             "引擎给出的候选（已按规则打分排序）："]
    for i, c in enumerate(rec["candidates"], 1):
        line = (f"{i}. {_track_line(c['track'])}｜BPM 差 {c['bpm_diff']}｜"
                f"{c['camelot_relation']}｜能量差 {c['energy_diff']}｜得分 {c['score']}")
        if c["low_confidence"]:
            line += "｜调性为音频估算，置信度低"
        lines.append(line)
    text = _deepseek_chat([
        {"role": "system", "content":
         "你是一位经验丰富的 DJ，帮用户理解自动推荐引擎为什么这样接歌。"
         "只能依据给出的数据说话，不许编造数据里没有的事实（如唱法、年代、厂牌）。"
         "语气像懂行的朋友，简洁有料。"},
        {"role": "user", "content":
         "\n".join(lines) +
         "\n\n请用中文写一段 150–250 字的解读：先说种子歌的特点，再逐首点评候选"
         "为什么接得上（BPM、调性关系、能量），最后一句给出你的首选和理由。"
         "用分行列点，不要用 Markdown 表格。"}])
    return {"text": text, "model": _deepseek_model()}


@app.post("/api/ai/explain-arrange")
def explain_arrange(body: ArrangeIn):
    """编排 AI 解说：复用编排引擎的结果，讲清整份歌单的能量弧线。"""
    res = arrange(ArrangeIn(start=body.start, minutes=body.minutes,
                            template=body.template))
    tpl_cn = {"warmup": "热场（能量平缓爬升）",
              "ramp": "爬升（能量一路涨到高点）",
              "peak": "高能（大部分时间顶在高位）"}[res["template"]]
    lines = [f"编排模板：{tpl_cn}｜目标 {res['target_minutes']} 分钟，"
             f"实际 {res['actual_minutes']} 分钟，共 {res['track_count']} 首"]
    for item in res["chain"]:
        lines.append(f"{item['position']}. {_track_line(item['track'])}｜{item['reason']}")
    text = _deepseek_chat([
        {"role": "system", "content":
         "你是一位经验丰富的 DJ，帮用户解读一份自动编排的歌单。"
         "只能依据给出的数据说话，不许编造数据里没有的事实。"
         "语气像懂行的朋友，简洁有料。"},
        {"role": "user", "content":
         "\n".join(lines) +
         "\n\n请用中文写一段 180–280 字的解说：这份编排的整体能量弧线怎么走、"
         "BPM 是怎么一步步挪的、哪一两步过渡最巧妙或最需要注意，最后一句总评。"
         "用分行列点，不要用 Markdown 表格。"}])
    return {"text": text, "template": res["template"],
            "track_count": res["track_count"]}


class ParseCmdIn(BaseModel):
    text: str


@app.post("/api/ai/parse-command")
def parse_command(body: ParseCmdIn):
    """一句话指令解析：LLM 只负责把人话翻成参数，参数逐项校验、编排仍走引擎。"""
    raw = _deepseek_chat([
        {"role": "system", "content":
         "你把 DJ 的一句话需求解析成结构化参数。只输出一个 JSON 对象，不要"
         "任何其他文字。字段：start（起点歌名的一部分，字符串，用户没提就填"
         "空字符串）、minutes（总时长分钟数，没提默认 30）、template"
         "（warmup=热场平缓 / ramp=逐渐爬升变炸 / peak=高能顶格，只能三选一）。"},
        {"role": "user", "content": body.text}], max_tokens=200)
    try:
        obj = _json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    except Exception:
        raise HTTPException(
            502, "没太听懂这句，换个说法试试（例：用 Cold Heart 开头排 40 分钟越来越炸的单）")
    start = str(obj.get("start") or "").strip()
    try:
        minutes = float(obj.get("minutes") or 30)
    except Exception:
        minutes = 30
    minutes = max(5.0, min(minutes, 240.0))
    template = obj.get("template") if obj.get("template") in (
        "warmup", "ramp", "peak") else "ramp"
    if start:
        tracks = rows("SELECT file_name FROM tracks")
        hits = [t for t in tracks if start.lower() in t["file_name"].lower()]
        if not hits:
            raise HTTPException(404, f"曲库里没有歌名包含「{start}」的歌，换一首起点试试")
        start = hits[0]["file_name"]
    return {"start": start, "minutes": minutes, "template": template}


def _wait_port(port=8000, timeout=15.0):
    import socket
    import time

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


if __name__ == "__main__":
    print(f"曲库数据库：{os.path.abspath(DB)}")
    try:
        import webview
    except ImportError:
        webview = None
    if webview is None:
        # 没有 pywebview 时退回老模式：服务跑在前台，手动开浏览器
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        # v0.9 桌面壳模式：服务在后台线程，主线程开独立应用窗口
        import threading

        def _serve():
            uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

        threading.Thread(target=_serve, daemon=True).start()
        if not _wait_port():
            raise RuntimeError("本地服务启动超时")

        class _Api:
            """给前端的原生桥（v1.0）：打开系统文件夹选择框。"""

            def pick_folder(self):
                try:
                    r = webview.windows[0].create_file_dialog(
                        webview.FOLDER_DIALOG)
                    return r[0] if r else None
                except Exception:
                    return None

        webview.create_window("DJ AI 产品", "http://127.0.0.1:8000/?desktop=1",
                              width=1320, height=880, min_size=(900, 600),
                              js_api=_Api())
        webview.start()
