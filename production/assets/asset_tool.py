"""
asset_tool — the Archive asset library: provenance manifest, licence checks, credits, and fetchers.

The manifest (assets/manifest.json, tracked in git) records every third-party asset: what it is, where it came
from, who made it, its licence, what attribution it needs, when it was downloaded, and an exact version
(git commit or sha256). The binaries live in assets/cache/ (git-ignored) or in external storage, and are
rebuilt with the fetch commands.

    python production/assets/asset_tool.py verify                    # licence + completeness + cache check
    python production/assets/asset_tool.py credits --episode a003    # -> videos/<ep>/ATTRIBUTION.md text
    python production/assets/asset_tool.py add --id ... --name ... --kind sfx --source-url ... --creator ...
           --license CC0-1.0 --license-url ... [--attribution "..."] --path assets/cache/sfx/wind.wav
    python production/assets/asset_tool.py fetch-samples             # VSCO 2 CE + VCSL subsets (CC0) via git
    python production/assets/asset_tool.py fetch-polyhaven <slug> --type hdris|textures|models [--res 1k]
    python production/assets/asset_tool.py fetch-ambientcg <AssetId> [--res 1K-JPG]
    python production/assets/asset_tool.py fetch-freesound <sound_id>   # needs FREESOUND_TOKEN (OAuth2); refuses NC
Network: the fetchers need the provider's host to be reachable (your PC, or a cloud environment whose
allowlist includes it). Licences are read from the provider's API where one exists, never assumed.
"""
import os, sys, json, glob, hashlib, argparse, datetime, subprocess, urllib.request, shutil, zipfile, io

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MANIFEST = os.path.join(ROOT, "assets", "manifest.json")
CACHE = os.path.join(ROOT, "assets", "cache")

# licence policy for published videos (commercial, monetised)
ALLOWED = {"CC0-1.0": "public domain dedication", "PD": "public domain",
           "CC-BY-4.0": "attribution required", "CC-BY-3.0": "attribution required",
           "Pixabay-Content-License": "no attribution; some music is registered with Content ID — keep the licence file",
           "Sonniss-GDC": "royalty-free, no attribution; must not be used to train AI; no resale of the raw sounds",
           "Kenney-CC0": "CC0 (kenney.nl)"}
REJECT_TOKENS = ("NC", "ND", "NonCommercial", "NoDerivatives", "Sampling")
REVIEW_TOKENS = ("SA", "ShareAlike", "GPL")
REQUIRED = ("id", "name", "kind", "source_url", "creator", "license", "license_url", "download_date", "path")
KINDS = ("model", "texture", "hdri", "material", "sfx", "music", "samples", "particle", "animation", "font")


def load():
    return json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"schema": 1, "assets": []}


def save(m):
    m["assets"].sort(key=lambda a: a["id"])
    tmp = MANIFEST + ".tmp"
    json.dump(m, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, MANIFEST)


def sha256_of(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(os.path.relpath(p, ROOT).encode())
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def files_of(path):
    full = os.path.join(ROOT, path)
    if os.path.isdir(full):
        return [p for p in glob.glob(os.path.join(full, "**", "*"), recursive=True) if os.path.isfile(p)]
    return glob.glob(full)


def licence_verdict(lic):
    if lic in ALLOWED:
        return "ok", ALLOWED[lic]
    toks = lic.replace("-", " ").split()
    if any(t in toks for t in REJECT_TOKENS):
        return "reject", "non-commercial / no-derivatives licences can't be used in monetised videos"
    if any(t in toks for t in REVIEW_TOKENS):
        return "review", "share-alike / copyleft: needs a decision before use in a video"
    return "review", "unknown licence string: check it and add it to the policy"


def add_entry(**e):
    m = load()
    for k in REQUIRED:
        if not e.get(k):
            sys.exit(f"missing --{k.replace('_', '-')}")
    if e["kind"] not in KINDS:
        sys.exit(f"kind must be one of {KINDS}")
    verdict, why = licence_verdict(e["license"])
    if verdict == "reject":
        sys.exit(f"REFUSED: {e['license']}: {why}")
    fs = files_of(e["path"])
    e["files"] = len(fs)
    e.setdefault("sha256", sha256_of(fs) if fs else None)
    e["attribution_required"] = e["license"].startswith("CC-BY")
    m["assets"] = [a for a in m["assets"] if a["id"] != e["id"]] + [{k: v for k, v in e.items() if v is not None}]
    save(m)
    print("ADDED", e["id"], e["license"], f"({verdict}: {why})", e["files"], "files")


def verify(check_hash=False):
    m = load()
    bad = 0
    print(f"{'id':34} {'license':24} {'verdict':7} {'cached':>7}")
    for a in m["assets"]:
        miss = [k for k in REQUIRED if not a.get(k)]
        v, why = licence_verdict(a.get("license", ""))
        if a.get("license", "").startswith("CC-BY") and not a.get("attribution"):
            v, why = "error", "CC-BY without attribution text"
        fs = files_of(a["path"])
        cached = f"{len(fs)}/{a.get('files', '?')}"
        if check_hash and fs and a.get("sha256") and sha256_of(fs) != a["sha256"]:
            v, why = "error", "files changed since recorded (sha256 mismatch)"
        if miss:
            v, why = "error", "missing fields: " + ", ".join(miss)
        bad += v in ("error", "reject")
        print(f"{a['id']:34} {a.get('license', '?'):24} {v:7} {cached:>7}  {why if v != 'ok' else ''}")
    print(f"\n{len(m['assets'])} assets, {bad} problems")
    return bad


def credits(episode):
    m = load()
    used = [a for a in m["assets"] if episode in a.get("episodes", [])]
    need = [a for a in used if a.get("attribution_required")]
    lines = [f"# Credits and licences — {episode}", "", "Third-party assets used in this episode (from assets/manifest.json).", ""]
    if need:
        lines += ["## Attribution required (include in the video description)", ""]
        lines += [f"- {a['attribution']}" for a in need] + [""]
    lines += ["## All third-party assets", "", "| Asset | Creator | Licence | Source |", "|---|---|---|---|"]
    lines += [f"| {a['name']} | {a['creator']} | [{a['license']}]({a['license_url']}) | {a['source_url']} |" for a in used]
    print("\n".join(lines))


# ------------------------------------------------------------------------------------ fetchers --
def today():
    return datetime.date.today().isoformat()


def http_json(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "archive-asset-tool/1.0", **(headers or {})})
    return json.load(urllib.request.urlopen(req, timeout=60))


def http_get(url, dst, headers=None):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "archive-asset-tool/1.0", **(headers or {})})
    tmp = dst + ".part"
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as fh:
        shutil.copyfileobj(r, fh)
    os.replace(tmp, dst)
    return dst


SAMPLE_SETS = {   # CC0 orchestral samples from Versilian Studios; subsets used by the score kit
    "vsco2ce": ("https://github.com/sgossner/VSCO-2-CE.git", "VSCO 2 Community Edition", {
        "violin_sus": ("Strings/Violin Section/susVib", "*_v1.wav"), "viola_sus": ("Strings/Viola Section/susvib", "*"),
        "cello_sus": ("Strings/Cello Section/susvib", "*"), "cello_trem": ("Strings/Cello Section/trem", "*"),
        "violin_pizz": ("Strings/Violin Section/Pizz", "*_v1_rr1.wav"), "cello_pizz": ("Strings/Cello Section/pizzT", "*"),
        "harp": ("Strings/Harp", "*.wav"), "flute_sus": ("Woodwinds/Flute/susNV", "*_v1_1.wav"),
        "horn_sus": ("Brass/F Horn/sus", "*_v1_1.wav")}),
    "vcsl": ("https://github.com/sgossner/VCSL.git", "Versilian Community Sample Library", {
        "piano": ("Chordophones/Zithers/Grand Piano, Steinway B/Sus", "*_vl2_rr1.wav"),
        "glock": ("Idiophones/Struck Idiophones/Glockenspiel", "glock_medium*.wav"),
        "chimes": ("Idiophones/Struck Idiophones/Hand Chimes", "*.wav"),
        "marktrees": ("Idiophones/Struck Idiophones/Mark Trees/Legacy", "*.wav"),
        "belltree": ("Idiophones/Struck Idiophones/Bell Tree/Stroke", "*.wav"),
        "framedrum": ("Membranophones/Struck Membranophones/Frame Drum", "*.wav")}),
}


def fetch_samples(workdir=None):
    """Sparse-clone the CC0 sample sets, copy the used subsets to assets/cache/samples, record provenance."""
    import fnmatch
    workdir = workdir or os.path.join(CACHE, "_src")
    for key, (url, title, subsets) in SAMPLE_SETS.items():
        src = os.path.join(workdir, key)
        if not os.path.isdir(src):
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1", url, src], check=True)
        dirs = [f"/{d}/" for d, _ in subsets.values()] + ["/LICENSE"]
        subprocess.run(["git", "-C", src, "sparse-checkout", "set", "--no-cone"] + dirs, check=True)
        subprocess.run(["git", "-C", src, "checkout", "-q"], check=True)
        commit = subprocess.run(["git", "-C", src, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        lic = open(os.path.join(src, "LICENSE"), errors="ignore").read(400)
        if "CC0" not in lic:
            sys.exit(f"{key}: LICENSE is not CC0 any more — stop and review")
        for inst, (d, pat) in subsets.items():
            dst = os.path.join(CACHE, "samples", inst)
            os.makedirs(dst, exist_ok=True)
            for f in os.listdir(os.path.join(src, d)):
                if fnmatch.fnmatch(f, pat) and f.lower().endswith(".wav"):
                    shutil.copy2(os.path.join(src, d, f), os.path.join(dst, f))
            add_entry(id=f"samples/{key}/{inst}", name=f"{title} — {inst}", kind="samples",
                      source_url=f"{url[:-4]}/tree/{commit}/{d}", creator="Versilian Studios LLC (Sam Gossner et al.)",
                      license="CC0-1.0", license_url="https://creativecommons.org/publicdomain/zero/1.0/",
                      download_date=today(), path=f"assets/cache/samples/{inst}", version=commit,
                      attribution="Courtesy credit (not required): Versilian Studios — VSCO 2 CE / VCSL (CC0)",
                      episodes=["a003"], notes="Selected articulation/velocity subset; see production/assets/asset_tool.py SAMPLE_SETS")


def fetch_polyhaven(slug, typ, res="1k"):
    info = http_json(f"https://api.polyhaven.com/info/{slug}")
    files = http_json(f"https://api.polyhaven.com/files/{slug}")
    authors = ", ".join(info.get("authors", {}).keys())
    dst_dir = os.path.join(CACHE, "polyhaven", typ, slug)
    if typ == "hdris":
        f = files["hdri"][res]["exr"]
        http_get(f["url"], os.path.join(dst_dir, os.path.basename(f["url"])))
    else:
        fmt = "blend" if "blend" in files else "gltf"
        f = files[fmt][res][fmt]
        http_get(f["url"], os.path.join(dst_dir, os.path.basename(f["url"])))
        for inc in f.get("include", {}).items():
            http_get(inc[1]["url"], os.path.join(dst_dir, inc[0]))
    add_entry(id=f"polyhaven/{typ}/{slug}", name=info.get("name", slug), kind={"hdris": "hdri", "textures": "texture", "models": "model"}[typ],
              source_url=f"https://polyhaven.com/a/{slug}", creator=authors or "Poly Haven", license="CC0-1.0",
              license_url="https://polyhaven.com/license", download_date=today(), path=os.path.relpath(dst_dir, ROOT),
              version=str(info.get("date_published", "")), attribution="Courtesy credit (not required): Poly Haven")


def fetch_ambientcg(asset_id, res="1K-JPG"):
    data = http_json(f"https://ambientcg.com/api/v2/full_json?id={asset_id}&include=downloadData")
    a = data["foundAssets"][0]
    dl = [d for d in a["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"] if d["attribute"] == res][0]
    dst_dir = os.path.join(CACHE, "ambientcg", asset_id)
    os.makedirs(dst_dir, exist_ok=True)
    req = urllib.request.Request(dl["downloadLink"], headers={"User-Agent": "archive-asset-tool/1.0"})
    zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(req, timeout=300).read())).extractall(dst_dir)
    add_entry(id=f"ambientcg/{asset_id}", name=asset_id, kind="material", source_url=f"https://ambientcg.com/view?id={asset_id}",
              creator="ambientCG (Lennart Demes)", license="CC0-1.0", license_url="https://docs.ambientcg.com/license/",
              download_date=today(), path=os.path.relpath(dst_dir, ROOT), version=res)


FS_LICENSES = {"Creative Commons 0": "CC0-1.0", "http://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0",
               "Attribution": "CC-BY-4.0", "https://creativecommons.org/licenses/by/4.0/": "CC-BY-4.0",
               "http://creativecommons.org/licenses/by/3.0/": "CC-BY-3.0"}


def fetch_freesound(sound_id):
    tok = os.environ.get("FREESOUND_TOKEN")
    if not tok:
        sys.exit("FREESOUND_TOKEN (OAuth2 access token) is required to download originals")
    h = {"Authorization": f"Bearer {tok}"}
    s = http_json(f"https://freesound.org/apiv2/sounds/{sound_id}/?fields=id,name,username,license,url,type", h)
    lic = FS_LICENSES.get(s["license"], s["license"])
    verdict, why = licence_verdict(lic if lic in ALLOWED else ("NC" if "nc" in s["license"].lower() else s["license"]))
    if verdict != "ok":
        sys.exit(f"REFUSED {sound_id}: {s['license']} ({why})")
    dst = os.path.join(CACHE, "sfx", "freesound", f"{sound_id}_{s['name']}".replace("/", "_"))
    http_get(f"https://freesound.org/apiv2/sounds/{sound_id}/download/", dst, h)
    add_entry(id=f"freesound/{sound_id}", name=s["name"], kind="sfx", source_url=s["url"], creator=s["username"],
              license=lic, license_url=s["license"], download_date=today(), path=os.path.relpath(dst, ROOT),
              attribution=(f"\"{s['name']}\" by {s['username']} ({s['url']}), {lic}" if lic.startswith("CC-BY") else None))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify"); v.add_argument("--hash", action="store_true")
    c = sub.add_parser("credits"); c.add_argument("--episode", required=True)
    ad = sub.add_parser("add")
    for k in REQUIRED + ("attribution", "version", "notes"):
        if k not in ("download_date",):
            ad.add_argument("--" + k.replace("_", "-"), required=k in REQUIRED)
    ad.add_argument("--episodes", nargs="*", default=[])
    sub.add_parser("fetch-samples")
    ph = sub.add_parser("fetch-polyhaven"); ph.add_argument("slug"); ph.add_argument("--type", default="hdris"); ph.add_argument("--res", default="1k")
    ac = sub.add_parser("fetch-ambientcg"); ac.add_argument("asset_id"); ac.add_argument("--res", default="1K-JPG")
    fs = sub.add_parser("fetch-freesound"); fs.add_argument("sound_id")
    a = ap.parse_args()
    if a.cmd == "verify":
        sys.exit(1 if verify(a.hash) else 0)
    if a.cmd == "credits":
        credits(a.episode)
    if a.cmd == "add":
        add_entry(**{k: v for k, v in vars(a).items() if k != "cmd"}, download_date=today())
    if a.cmd == "fetch-samples":
        fetch_samples()
    if a.cmd == "fetch-polyhaven":
        fetch_polyhaven(a.slug, a.type, a.res)
    if a.cmd == "fetch-ambientcg":
        fetch_ambientcg(a.asset_id, a.res)
    if a.cmd == "fetch-freesound":
        fetch_freesound(a.sound_id)


if __name__ == "__main__":
    main()
