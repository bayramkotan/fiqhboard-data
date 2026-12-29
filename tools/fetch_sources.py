"""The texts the positions are taken from, fetched from the Open Islamic Repo into sources/ — pinned, checked,
reproducible.

    python tools/fetch_sources.py            fetch what sources/sources.json does not have yet (or has changed)
    python tools/fetch_sources.py --check    every text is there and has the hash written in sources.json
    python tools/fetch_sources.py --all      fetch every text again
    python tools/fetch_sources.py --relink   record where each text already here lives in the Open Islamic Repo,
                                             after checking that the repo holds the same bytes (its catalog's SHA-256)

Each work in works.json is mapped below to one text: the printed edition the volume and page of a position refer to.
The texts come from the Open Islamic Repo (github.com/openislamicrepo/openislamicrepo, openislamicrepo.com), which
keeps every text it gathers byte for byte under text/<source>/<death year>/<file>, with where it was taken from; the
files below came there from OpenITI's release v2025.1.9. They are downloaded at a pinned commit of the repo, so a
fetch is reproducible; if the Open Islamic Repo cannot be reached, OpenITI's own release is asked instead. They are
written to sources/<work>/ unchanged (mARkdown: "PageV02P135" closes page 135 of volume 2), and sources/sources.json
records each one's Open Islamic Repo id, file and commit, its first source, its edition and its SHA-256.

Run from the root of fiqhboard-data.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sources"
REPO = "https://github.com/OpenITI/RELEASE"          # the first source of the texts, asked only as a fallback
RELEASE = "v2025.1.9"
OIR = "https://github.com/openislamicrepo/openislamicrepo"
OIR_RAW = "https://raw.githubusercontent.com/openislamicrepo/openislamicrepo"
OIR_INDEX = OIR + "/releases/latest/download/index.json"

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


def oir_path(version: str) -> str:
    """Where the Open Islamic Repo keeps an OpenITI text: text/openiti/<death year>/<file>."""
    file = version.removesuffix(".mARkdown")
    return f"text/openiti/{file[:4]}/{file}"


def oir_commit() -> str:
    out = subprocess.run(["git", "ls-remote", OIR, "HEAD"], capture_output=True, text=True, check=True).stdout
    return out.split()[0]


def get(url: str) -> bytes:
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fiqhboard-data"}), timeout=120) as r:
        return r.read()


def oir_record(version: str, commit: str) -> dict:
    path = oir_path(version)
    return {"oir_text": f"{OIR}/blob/{commit}/{path}", "oir_commit": commit}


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


def relink() -> int:
    """Record the Open Islamic Repo file and commit of every text already here, once the repo's catalog shows it
    holds the same bytes."""
    m = manifest()
    index = json.loads(get(OIR_INDEX))
    sums = {x.get("path"): x.get("checksum_sha256") for r in index for x in r.get("sources", [])}
    commit = oir_commit()
    bad = 0
    for work, e in m["works"].items():
        path = oir_path(e["version"])
        if sums.get(path) != e.get("sha256"):
            print(f"  {work}: the Open Islamic Repo does not hold the same text at {path}")
            bad += 1
            continue
        keep = {k: v for k, v in e.items() if k not in ("oir_text", "oir_commit")}
        ordered = {}
        for k, v in keep.items():
            ordered[k] = v
            if k == "oir_url":
                ordered.update(oir_record(e["version"], commit))
        if "oir_text" not in ordered:
            ordered.update(oir_record(e["version"], commit))
        m["works"][work] = ordered
        print(f"  {work:<12} {path}")
    (OUT / "sources.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote sources/sources.json ({len(m['works']) - bad} of {len(m['works'])} texts in the Open Islamic Repo)")
    return 1 if bad else 0


def fetch(everything: bool) -> int:
    m = manifest()
    todo = {w: v for w, v in WORKS.items()
            if everything or m["works"].get(w, {}).get("version") != v or not (OUT / w / v).is_file()}
    if not todo:
        print("every text is already here: python tools/fetch_sources.py --check")
        return 0
    commit = oir_commit()
    print(f"Open Islamic Repo {commit[:10]}: {len(todo)} text(s) …")
    for work, version in todo.items():
        try:
            body, via = get(f"{OIR_RAW}/{commit}/{oir_path(version)}"), "oir"
        except OSError as e:                                    # the repo cannot be reached: OpenITI's own release
            print(f"  {work}: Open Islamic Repo: {e}; asking OpenITI", file=sys.stderr)
            body, via = get(f"https://raw.githubusercontent.com/OpenITI/RELEASE/{RELEASE}/{path_of(version)}"), "openiti"
        (OUT / work).mkdir(parents=True, exist_ok=True)
        for old in (OUT / work).iterdir():                      # a version replaced by another goes
            if not old.name.startswith(version):
                old.unlink()
        dst = OUT / work / version
        dst.write_bytes(body)
        text = body.decode("utf-8-sig")
        m["works"][work] = {"version": version, **oir_of(work), **(oir_record(version, commit) if via == "oir" else {}),
                            "openiti": f"{REPO}/tree/{RELEASE}/{path_of(version)}", "release": RELEASE,
                            "bytes": dst.stat().st_size, "sha256": sha256(dst), **edition(text)}
        e = m["works"][work]
        print(f"  {work:<12} {e.get('publisher', '?')[:40]:<40} {e['page_markers']:>6} pages  "
              f"{e['bytes'] // 1024:>6} KB  ({via})")
    m["release"] = RELEASE
    m["works"] = {w: m["works"][w] for w in WORKS if w in m["works"]}
    (OUT / "sources.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote sources/sources.json")
    return check()


if __name__ == "__main__":
    sys.exit(check() if "--check" in sys.argv else relink() if "--relink" in sys.argv else fetch("--all" in sys.argv))
