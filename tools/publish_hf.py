"""Copy fiqhboard-data to Hugging Face, as openislamicrepo, openworldrepo and isnady-data are copied there.

    python tools/publish_hf.py ~/Github/fiqhboard-data [--repo-id fiqhboard/fiqhboard-data] [--no-delete] [--dry-run]

Bayram (2027-01-01): "openislamicrepo ve openworldrepo da yaptigimiz gibi fiqhboard'un datasini hugginface'e koyabilir
miyiz?" — GitHub (bayramkotan/fiqhboard-data, mirrored at kotan-tech) stays the main place;
huggingface.co/datasets/fiqhboard/fiqhboard-data is its full copy, the same folders and files:

  * every file git keeps in the repository (catalog.json, topics/, terms/, sources/ with the texts …), without .git;
  * README.md: the dataset card Hugging Face reads (languages, tags, licence), the counts, a table of every book with
    its work in openislamicrepo (OIR ID and link), its edition and its licence, then the repository's own README;
  * the files on Hugging Face that are no longer in the folder are deleted, so the two stay clones of each other;
    --no-delete keeps them.

Sign in once with a Write token of an account in the fiqhboard organization (python -c "from huggingface_hub import
login; login()"); a run stopped half way is run again and what was sent already is not sent twice. Needs
huggingface_hub.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "fiqhboard/fiqhboard-data"
KEEP = {"README.md", ".gitattributes"}          # on Hugging Face and never deleted: the card, the storage rules
SCHOOLS = {"hanafi": "Hanafi", "maliki": "Maliki", "shafii": "Shafi'i", "hanbali": "Hanbali"}


def _json(repo: Path, name: str):
    return json.loads((repo / name).read_text(encoding="utf-8"))


def counts(repo: Path) -> dict:
    topics = sorted((repo / "topics").glob("*/*.json"))
    questions = positions = 0
    for f in topics:
        for q in json.loads(f.read_text(encoding="utf-8"))["questions"]:
            questions += 1
            positions += len(q.get("positions", {}))
    return {"topics": len(topics), "questions": questions, "positions": positions}


def card(repo: Path) -> str:
    """The dataset card: the YAML Hugging Face reads, a short head, the table of books, then the repository's README."""
    works = _json(repo, "works.json")
    works = works.get("works", works) if isinstance(works, dict) else works
    texts = _json(repo, "sources/sources.json")["works"]
    n = counts(repo)
    yaml = ["---", "pretty_name: fiqhboard-data", "license: other",
            "license_name: mit-data-cc-by-nc-sa-4.0-texts",
            "language:", "- ar", "- en", "- tr",
            "tags:", "- fiqh", "- islamic-law", "- madhhab", "- hanafi", "- maliki", "- shafii", "- hanbali",
            "- islamic-studies", "- classical-arabic", "- arabic",
            "task_categories:", "- question-answering", "- text-retrieval",
            "size_categories:", "- n<1K", "viewer: false", "---", ""]
    head = [
        "# fiqhboard-data",
        "",
        ("The data of [fiqhboard](https://fiqhboard.com): the four Sunni schools side by side, one question per row, "
         "every position in its school's own terms, read from its book with the volume and page of a named edition, "
         "the passage itself and its evidence. The desktop app, the phone app, the `fqb` command line and "
         "fiqhboard.com all read it. For learning, not fatwa."),
        "",
        ("This is a full copy of the GitHub repository [bayramkotan/fiqhboard-data]"
         "(https://github.com/bayramkotan/fiqhboard-data), the main place: the same folders and files. Each book carries "
         "its permanent ID in [openislamicrepo](https://openislamicrepo.com), the open catalog of Islamic works."),
        "",
        (f"**{n['topics']} topics, {n['questions']} questions, {n['positions']} positions, {len(works)} books** "
         f"(the full Arabic text of {len(texts)} of them in `sources/`)."),
        "",
        "| Book | School | Key | openislamicrepo | Edition | Licence |",
        "|---|---|---|---|---|---|",
    ]
    for w in works:
        oid = w.get("oir") or (texts.get(w["id"]) or {}).get("oir")
        link = f"[{oid}](https://openislamicrepo.com/{oid})" if oid else "—"
        title = f"{w.get('title', w['id'])} ({w.get('title_ar', '')}), {w.get('author', '')}".replace("|", "/")
        edition = (w.get("edition") or "").replace("|", "/")
        licence = "CC BY-NC-SA 4.0" if w["id"] in texts else "as its source gives"
        head.append(f"| {title} | {SCHOOLS.get(w.get('school'), w.get('school') or '')} | `{w['id']}` | {link} | "
                    f"{edition} | {licence} |")
    head += ["", "The data itself (the JSON files) is MIT, © Kotan Tech. The texts in `sources/` come from openislamicrepo; "
             "each book's OIR page gives where its text was first published and under which licence."]
    readme = repo / "README.md"
    body = readme.read_text(encoding="utf-8") if readme.exists() else ""
    return "\n".join(yaml + head + ["", "---", "", body])


def local_files(repo: Path) -> set[str]:
    """What is copied: the files git keeps in fiqhboard-data (nothing it ignores, nothing of this computer's own)."""
    listed = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, check=True).stdout
    return {f for f in listed.decode("utf-8").split("\0") if f and f != "README.md" and (repo / f).is_file()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repo", help="the fiqhboard-data folder")
    ap.add_argument("--repo-id", default=REPO, help=f"the dataset on Hugging Face (default {REPO})")
    ap.add_argument("--no-delete", action="store_true", help="keep the files Hugging Face has and the folder has not")
    ap.add_argument("--dry-run", action="store_true", help="say what would be done; change nothing")
    a = ap.parse_args()
    repo = Path(a.repo).expanduser().resolve()
    if not (repo / "catalog.json").exists() or not (repo / "works.json").exists():
        print(f"{repo} is not fiqhboard-data (no catalog.json / works.json)", file=sys.stderr)
        return 2
    files = local_files(repo)
    size = sum((repo / f).stat().st_size for f in files)
    print(f"{len(files):,} files, {size / 1e6:,.1f} MB → https://huggingface.co/datasets/{a.repo_id}")
    text = card(repo)
    if a.dry_run:
        print(text[:2500])
        return 0
    from huggingface_hub import CommitOperationDelete, HfApi

    api = HfApi()
    who = api.whoami()
    print(f"signed in as {who['name']}")
    api.create_repo(a.repo_id, repo_type="dataset", exist_ok=True, private=False)
    # one commit per top folder (topics/, terms/, sources/ …), each made the same as the folder here: what is there
    # and not here goes in the same commit (delete_patterns); a run stopped half way is run again, and what was sent
    # already is not sent twice (the files are stored by their content)
    tops = sorted({f.split("/", 1)[0] for f in files if "/" in f})
    for top in tops:
        inside = sorted(f.split("/", 1)[1] for f in files if f.startswith(top + "/"))
        print(f"  {top}/ … {len(inside):,} files", flush=True)
        api.upload_folder(repo_id=a.repo_id, repo_type="dataset", folder_path=str(repo / top), path_in_repo=top,
                          allow_patterns=inside, delete_patterns=None if a.no_delete else "*",
                          commit_message=f"{top}/ as in fiqhboard-data")
    roots = sorted(f for f in files if "/" not in f)
    if roots:
        api.upload_folder(repo_id=a.repo_id, repo_type="dataset", folder_path=str(repo), allow_patterns=roots,
                          commit_message="The files at the top of fiqhboard-data")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "README.md"
        path.write_text(text, encoding="utf-8")
        api.upload_file(path_or_fileobj=str(path), path_in_repo="README.md", repo_id=a.repo_id, repo_type="dataset",
                        commit_message="The dataset card: the books, their licences and their OIR IDs")
    if not a.no_delete:
        # a top folder or file gone from fiqhboard-data altogether (inside each folder, upload_folder has done it)
        there = set(api.list_repo_files(a.repo_id, repo_type="dataset"))
        gone = sorted(f for f in there - files - KEEP if f.split("/", 1)[0] not in tops)
        for i in range(0, len(gone), 500):
            part = gone[i:i + 500]
            api.create_commit(a.repo_id, repo_type="dataset", operations=[CommitOperationDelete(f) for f in part],
                              commit_message=f"Files no longer in fiqhboard-data ({len(part)})")
        print(f"{len(gone)} files no longer in fiqhboard-data deleted on Hugging Face")
    there = set(api.list_repo_files(a.repo_id, repo_type="dataset"))
    missing = files - there
    if missing:
        print(f"{len(missing)} files did not arrive, e.g. {sorted(missing)[:5]}: run it again", file=sys.stderr)
        return 1
    print(f"done: every file is on https://huggingface.co/datasets/{a.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
