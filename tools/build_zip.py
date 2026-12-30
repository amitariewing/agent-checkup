"""Builds the Claude Duet skill zip from the text file in personal/.
Run: python3 tools/build_zip.py OUTPUT_FOLDER
The same text always gives the same zip, so anyone can build it and compare."""
import hashlib, os, sys, zipfile
NAME = "withwings-agent-checkup-duet"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

def build(folder):
    with open(os.path.join(ROOT, "personal", NAME + ".md"), "rb") as f: text = f.read()
    os.makedirs(folder, exist_ok=True); path = os.path.join(folder, NAME + ".zip")
    entry = zipfile.ZipInfo(NAME + "/SKILL.md", (2027, 1, 1, 0, 0, 0)); entry.create_system = 3; entry.external_attr = 0o644 << 16
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z: z.writestr(entry, text)
    return path

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    p = build(sys.argv[1])
    with open(p, "rb") as f: print(hashlib.sha256(f.read()).hexdigest(), p)
