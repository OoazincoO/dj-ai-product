# 检查 FLAC/MP3 文件自带的标签里有没有现成的 BPM / 调性
# 用法：
#   py -3.12 -m pip install mutagen
#   py -3.12 check_tags_1203.py "C:\Djmusic\all"
# 它只读标签、不改文件。把每个文件的所有标签原样打印出来，
# 重点看有没有 bpm / key / initialkey / tbpm 之类的字段。
import os
import sys

folder = sys.argv[1] if len(sys.argv) > 1 else r"C:\Djmusic\all"
files = [f for f in sorted(os.listdir(folder))
         if f.lower().endswith((".flac", ".mp3", ".m4a", ".wav", ".ogg"))][:5]

try:
    from mutagen import File as MutagenFile
except ImportError:
    print("先装一下：py -3.12 -m pip install mutagen")
    sys.exit(1)

for name in files:
    path = os.path.join(folder, name)
    print("=" * 60)
    print(name)
    audio = MutagenFile(path)
    if audio is None or not getattr(audio, "tags", None):
        print("  （没有内嵌标签）")
        continue
    for k, v in audio.tags.items():
        print(f"  {k}: {v}")
print("=" * 60)
print("看完告诉小吉米：上面有没有带 bpm / key 字样的行。")
