import sys, os, zipfile
src, out = sys.argv[1], sys.argv[2]
files = []
for root, dirs, fs in os.walk(src):
    dirs.sort()
    for f in sorted(fs):
        p = os.path.join(root, f)
        files.append((p, os.path.relpath(p, src).replace("\\", "/")))
tmp = out + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
    for p, arc in files:
        z.write(p, arc)
with zipfile.ZipFile(tmp) as z:
    assert z.testzip() is None and len(z.namelist()) == len(files)
os.replace(tmp, out)
print(len(files), "files ->", out)
