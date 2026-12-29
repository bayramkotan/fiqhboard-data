"""The texts the positions are taken from, fetched from OpenITI into sources/ — pinned, checked, reproducible.

    python tools/fetch_sources.py            fetch what sources/sources.json does not have yet (or has changed)
    python tools/fetch_sources.py --check    every text is there and has the hash written in sources.json
    python tools/fetch_sources.py --all      fetch every text again

Each work in works.json is mapped below to one OpenITI version: the printed edition the volume and page of a
position refer to. The texts come from the OpenITI release named in RELEASE (github.com/OpenITI/RELEASE, a git
tag), with git's sparse checkout, so only these files are downloaded, never the 10 GB corpus. They are written to
sources/<work>/ unchanged (OpenITI mARkdown: "PageV02P135" closes page 135 of volume 2), with their metadata file,
and sources/sources.json records where each came from, its edition and its SHA-256.

Needs git. Run from the root of fiqhboard-data.
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sources"
REPO = "https://github.com/OpenITI/RELEASE"
RELEASE = "v2025.1.9"

# work id (works.json) → the OpenITI version whose printed edition the positions cite
WORKS = {
    "quduri": "0428AbuHusaynQuduri.Mukhtasar.Sham19Y0124336-ara1",
    "hidaya": "0593BurhanDinFarghaniMarghinani.HidayaFiSharhBidaya.Shamela0011820-ara1",
    "radd": "1252IbnCabidinDimashqi.RaddMukhtar.Shamela0021613-ara1",
    "khalil": "0767KhalilIbnIshaq.MukhtasarKhalil.Shamela0011355-ara1",
    "sharh_kabir": "1201AhmadDardirAbuBarakat.SharhKabir.JK000193-ara1",
    "minhaj": "0676Nawawi.MinhajTalibin.Shamela0012096-ara1",
    "tuhfa": "0974IbnHajarHaytami.TuhfatMuhtaj.Shamela0009059BK1-ara1",
    "umda": "0620IbnQudamaMaqdisi.CumdatFiqh.Shamela0011315-ara1",
    "kashshaf": "1051IbnYunusBuhutiHanbali.KashshafQinac.Shamela0021642-ara1",
    "bidaya": "0595IbnRushdHafid.BidayatMujtahid.Shamela0021739-ara1",
    "mughni": "0620IbnQudamaMaqdisi.Mughni.Shamela0008463-ara1",
    "kharashi": "1101IbnCabdAllahKharshi.SharhMukhtasarSayyidiKhalil.Shamela0000091-ara1",
    # the scholars: who learned from whom, where they met (the Scholars page)
    "siyar": "0748Dhahabi.SiyarAclamNubala.Shamela0010906-ara1.mARkdown",
}

META = {  # the header fields worth keeping, as Shamela and OpenITI name them
    "title": ("020.BookTITLE", "الكتاب"), "author": ("010.AuthorNAME", "المؤلف"), "editor": ("040.EdEDITOR", "المحقق"),
    "publisher": ("043.EdPUBLISHER", "الناشر"), "edition": ("041.EdNUMBER", "الطبعة"), "volumes": ("022.BookVOLS", "عدد الأجزاء"),
}


def path_of(version: str) -> str:
    author, book = version.split(".")[0], ".".join(version.split(".")[:2])
    return f"data/{author}/{book}/{version}"


def edition(text: str) -> dict:
    head = text.split("#META#Header#End#")[0]
    out = {}
    for key, names in META.items():
        for name in names:
            m = re.search(rf"#META#\s*{re.escape(name)}\s*:+\s*(.+)", head)
            if m and m.group(1).strip() not in ("", "NODATA", "NOTGIVEN", "None"):
                out[key] = m.group(1).strip()
                break
    pages = re.findall(r"PageV(\d+)P(\d+)", text)
    out["page_markers"] = len(pages)
    if pages:
        out["last_page"] = f"{int(pages[-1][0])}/{int(pages[-1][1])}"
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def manifest() -> dict:
    p = OUT / "sources.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"release": RELEASE, "works": {}}


def check() -> int:
    m = manifest()
    bad = []
    for work, version in WORKS.items():
        entry = m["works"].get(work)
        f = OUT / work / version
        if not entry or entry.get("version") != version:
            bad.append(f"{work}: not fetched ({version})")
        elif not f.is_file():
            bad.append(f"{work}: sources/{work}/{version} is missing")
        elif sha256(f) != entry["sha256"]:
            bad.append(f"{work}: sources/{work}/{version} differs from the release (SHA-256)")
    for line in bad:
        print(line)
    print(f"{len(WORKS) - len(bad)} of {len(WORKS)} texts in place ({m.get('release')})")
    return 1 if bad else 0


def oir_of(work: str) -> dict:
    """The work's Open Islamic Repo id and page (openislamicrepo.com), as works.json (or, for the Siyar,
    scholars.json) gives them; {} when it has none."""
    root = OUT.parent
    records = json.loads((root / "works.json").read_text(encoding="utf-8"))
    if (root / "scholars.json").is_file():
        records.append(json.loads((root / "scholars.json").read_text(encoding="utf-8")).get("work") or {})
    w = next((r for r in records if r.get("id") == work), {})
    return {k: w[k] for k in ("oir", "oir_url") if w.get(k)}


def fetch(everything: bool) -> int:
    m = manifest()
    todo = {w: v for w, v in WORKS.items()
            if everything or m["works"].get(w, {}).get("version") != v or not (OUT / w / v).is_file()}
    if not todo:
        print("every text is already here: python tools/fetch_sources.py --check")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "openiti"
        print(f"OpenITI {RELEASE}: {len(todo)} text(s), sparse checkout …")
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--filter=blob:none", "--no-checkout",
                        "--branch", RELEASE, REPO, str(clone)], check=True)
        wanted = [p for v in todo.values() for p in (path_of(v), path_of(v) + ".yml")]
        subprocess.run(["git", "-C", str(clone), "sparse-checkout", "set", "--no-cone", *wanted], check=True)
        subprocess.run(["git", "-C", str(clone), "checkout", "--quiet"], check=True)
        commit = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
        for work, version in todo.items():
            src = clone / path_of(version)
            if not src.is_file():
                print(f"{work}: {version} is not in {RELEASE}", file=sys.stderr)
                return 1
            (OUT / work).mkdir(parents=True, exist_ok=True)
            for old in (OUT / work).iterdir():                  # a version replaced by another goes
                if not old.name.startswith(version):
                    old.unlink()
            dst = OUT / work / version
            shutil.copyfile(src, dst)
            if (clone / (path_of(version) + ".yml")).is_file():
                shutil.copyfile(clone / (path_of(version) + ".yml"), OUT / work / (version + ".yml"))
            text = dst.read_text(encoding="utf-8-sig")
            m["works"][work] = {"version": version, "openiti": f"{REPO}/tree/{RELEASE}/{path_of(version)}",
                                **oir_of(work), "release": RELEASE, "commit": commit, "bytes": dst.stat().st_size,
                                "sha256": sha256(dst), **edition(text)}
            e = m["works"][work]
            print(f"  {work:<12} {e.get('publisher', '?')[:40]:<40} {e['page_markers']:>6} pages  "
                  f"{e['bytes'] // 1024:>6} KB")
    m["release"] = RELEASE
    m["works"] = {w: m["works"][w] for w in WORKS if w in m["works"]}
    (OUT / "sources.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote sources/sources.json")
    return check()


if __name__ == "__main__":
    sys.exit(check() if "--check" in sys.argv else fetch("--all" in sys.argv))
