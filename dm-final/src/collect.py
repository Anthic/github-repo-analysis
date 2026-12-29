"""Collect a random sample of public GitHub repositories owned by users whose
profile location mentions Bangladesh. One repository per owner.

Steps (each one resumes where it stopped):
  frame   split account-creation dates until every slice has <= 1000 users
  sample  draw users uniformly at random from the frame, pick one repo each
  detail  fetch repository metadata and recent commit times

Usage:
  python src/collect.py --batch pilot --target 150
Token: GITHUB_API in dm-final/.env. Standard library only.
No names, emails or README text are written to disk.
"""
import argparse, base64, csv, datetime as dt, json, os, random, re, sys, time
import urllib.error, urllib.request
from pathlib import Path

VERSION = "1.1"  # 1.1: smaller user requests (10 -> 3, split on failure); sampling rule unchanged
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SEED = 20261229
COMMIT_CAP = 100
README_NAMES = ["README.md", "readme.md", "Readme.md", "README.MD", "README", "README.rst", "README.txt"]


def token():
    if os.environ.get("GITHUB_API"):
        return os.environ["GITHUB_API"].strip()
    for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "GITHUB_API":
            return v.strip()
    sys.exit("GITHUB_API not found in .env")


TOKEN = token()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def gql(query, variables=None, tries=6):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    for attempt in range(tries):
        req = urllib.request.Request("https://api.github.com/graphql", body, {
            "Authorization": "Bearer " + TOKEN, "User-Agent": "dm-final-student-research",
            "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            if out.get("data"):
                return out["data"]
            err = str(out.get("errors"))[:300]
        except urllib.error.HTTPError as e:
            if e.code == 401:
                sys.exit("Token rejected (401)")
            err = f"HTTP {e.code}"
            if e.code in (403, 429):
                time.sleep(int(e.headers.get("Retry-After") or 30))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = str(e)
        print("  retry:", err, flush=True)
        time.sleep(2 ** attempt)
    raise RuntimeError("GitHub request failed: " + err)


def load_jsonl(p):
    return [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []


def append(p, rows):
    with p.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def user_query(a, b):
    return f"location:Bangladesh type:user created:{a}..{b}"


def build_frame(path, state_path, out_of_time):
    if path.exists():
        return json.loads(path.read_text())
    if state_path.exists():
        st = json.loads(state_path.read_text())
    else:
        end = dt.date.today() - dt.timedelta(days=1)
        todo, y = [], 2008
        while y <= end.year:
            for m in range(1, 13):
                a = dt.date(y, m, 1)
                b = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
                if a <= end:
                    todo.append([a.isoformat(), min(b, end).isoformat()])
            y += 1
        st = {"started": now(), "todo": todo, "leaves": []}
    while st["todo"]:
        if out_of_time():
            state_path.write_text(json.dumps(st)); return None
        part, st["todo"] = st["todo"][:10], st["todo"][10:]
        q = "query{" + " ".join(
            f'q{i}:search(type:USER,first:1,query:"{user_query(a, b)}"){{userCount}}'
            for i, (a, b) in enumerate(part)) + "}"
        d = gql(q)
        for i, (a, b) in enumerate(part):
            n = d[f"q{i}"]["userCount"]
            if n > 1000 and a != b:
                A, B = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
                mid = A + (B - A) // 2
                st["todo"] += [[a, mid.isoformat()], [(mid + dt.timedelta(days=1)).isoformat(), b]]
            elif n:
                st["leaves"].append({"from": a, "to": b, "count": n})
        time.sleep(0.5)
    st["leaves"].sort(key=lambda x: x["from"])
    frame = {"started": st["started"], "finished": now(), "total_users": sum(x["count"] for x in st["leaves"]),
             "leaves": st["leaves"]}
    path.write_text(json.dumps(frame, indent=1))
    return frame


def draw(frame, k):
    """k-th user of a fixed random order, as (slice index, rank inside slice)."""
    pool = [(i, r) for i, l in enumerate(frame["leaves"]) for r in range(min(l["count"], 1000))]
    random.Random(SEED).shuffle(pool)
    return pool[:k]


SAMPLE_FIELDS = """nodes{...on User{login databaseId createdAt
 repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER,orderBy:{field:CREATED_AT,direction:ASC}){
  totalCount nodes{id databaseId nameWithOwner isEmpty}}}}"""


def sample_users(frame, idx):
    parts, pool = [], draw(frame, idx[-1] + 1)
    for j, k in enumerate(idx):
        i, rank = pool[k]
        l = frame["leaves"][i]
        after = "" if rank == 0 else ',after:"%s"' % base64.b64encode(f"cursor:{rank}".encode()).decode()
        parts.append(f'u{j}:search(type:USER,first:1{after},query:"{user_query(l["from"], l["to"])}"){{{SAMPLE_FIELDS}}}')
    try:
        d, rows = gql("query{" + " ".join(parts) + "}", tries=6 if len(idx) == 1 else 2), []
    except RuntimeError:
        if len(idx) == 1:
            raise
        return [r for k in idx for r in sample_users(frame, [k])]
    for j, k in enumerate(idx):
        row = {"draw": k, "sampled_at": now(), "status": "user_not_returned"}
        nodes = [n for n in (d.get(f"u{j}") or {}).get("nodes", []) if n]
        if nodes:
            u = nodes[0]
            repos = [r for r in u["repositories"]["nodes"] if r and not r["isEmpty"]]
            row.update(owner_id=u["databaseId"], owner_created_at=u["createdAt"],
                       owner_public_repos=u["repositories"]["totalCount"], status="no_eligible_repo")
            if repos:
                pick = random.Random(SEED * 1000003 + k).choice(sorted(repos, key=lambda r: r["databaseId"]))
                row.update(status="selected", repo_node=pick["id"], repo_id=pick["databaseId"], repo=pick["nameWithOwner"])
        rows.append(row)
    return rows


DETAIL = """query($id:ID!){node(id:$id){...on Repository{
 url createdAt pushedAt diskUsage stargazerCount forkCount isArchived isTemplate description homepageUrl
 hasIssuesEnabled issues(states:OPEN){totalCount} pullRequests{totalCount} releases{totalCount}
 licenseInfo{spdxId} primaryLanguage{name}
 languages(first:20,orderBy:{field:SIZE,direction:DESC}){totalCount edges{size node{name}}}
 repositoryTopics(first:20){totalCount}
 owner{id}
 root:object(expression:"HEAD:"){...on Tree{entries{name type}}}
 wf:object(expression:"HEAD:.github/workflows"){...on Tree{entries{name}}}
 %s
 defaultBranchRef{target{...on Commit{history(first:%d){totalCount nodes{
   committedDate parents{totalCount} author{date user{id}}}}}}}
}}}""" % (" ".join(f'r{i}:object(expression:"HEAD:{n}"){{...on Blob{{text byteSize isTruncated}}}}'
                   for i, n in enumerate(README_NAMES)), COMMIT_CAP)


def detail(row, batch):
    r = gql(DETAIL, {"id": row["repo_node"]})["node"]
    if not r:
        return None
    readme = next((r[f"r{i}"] for i in range(len(README_NAMES)) if r.get(f"r{i}")), None)
    text = (readme or {}).get("text") or ""
    hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {"totalCount": 0, "nodes": []}
    owner = r["owner"]["id"]
    commits, authors = [], set()
    for c in hist["nodes"]:
        uid = ((c.get("author") or {}).get("user") or {}).get("id")
        authors.add(uid or "unlinked")
        commits.append({"author_date": (c.get("author") or {}).get("date"), "committed_date": c["committedDate"],
                        "by": "owner" if uid == owner else ("unlinked" if uid is None else "other"),
                        "parents": c["parents"]["totalCount"]})
    entries = [e["name"] for e in (r.get("root") or {}).get("entries", [])]
    return {"batch": batch, "draw": row["draw"], "source": "github_graphql_api", "collector": f"collect.py v{VERSION}",
            "collected_at": now(), "repo_id": row["repo_id"], "repo": row["repo"], "url": r["url"],
            "owner_id": row["owner_id"], "owner_created_at": row["owner_created_at"],
            "owner_public_repos": row["owner_public_repos"],
            "created_at": r["createdAt"], "pushed_at": r["pushedAt"], "size_kb": r["diskUsage"],
            "stars": r["stargazerCount"], "forks": r["forkCount"], "is_archived": r["isArchived"],
            "is_template": r["isTemplate"], "has_issues_enabled": r["hasIssuesEnabled"],
            "open_issues": r["issues"]["totalCount"], "pull_requests": r["pullRequests"]["totalCount"],
            "releases": r["releases"]["totalCount"], "topics": r["repositoryTopics"]["totalCount"],
            "has_description": bool((r["description"] or "").strip()), "has_homepage": bool((r["homepageUrl"] or "").strip()),
            "license": (r["licenseInfo"] or {}).get("spdxId"), "main_language": (r["primaryLanguage"] or {}).get("name"),
            "language_count": r["languages"]["totalCount"],
            "languages": {e["node"]["name"]: e["size"] for e in r["languages"]["edges"]},
            "root_entries": len(entries),
            "has_readme": readme is not None or any(e.lower().startswith("readme") for e in entries),
            "readme_words": len(re.findall(r"\w+", text)), "readme_bytes": (readme or {}).get("byteSize", 0),
            "has_ci": bool((r.get("wf") or {}).get("entries")),
            "has_tests": any(re.fullmatch(r"(tests?|__tests__|spec|e2e|cypress)", e.lower()) for e in entries),
            "commit_count": hist["totalCount"], "commits_fetched": len(commits),
            "distinct_authors_fetched": len(authors), "commits": commits}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--target", type=int, required=True)
    ap.add_argument("--start-draw", type=int, default=0, help="first position in the random order (use a fresh range per batch)")
    ap.add_argument("--max-seconds", type=int, default=10 ** 9)
    a = ap.parse_args()
    t0, started = time.time(), dt.datetime.now(dt.timezone(dt.timedelta(hours=6)))
    out_of_time = lambda: time.time() - t0 > a.max_seconds
    RAW.mkdir(parents=True, exist_ok=True)
    frame = build_frame(RAW / "frame.json", RAW / "frame_partial.json", out_of_time)
    if not frame:
        print("frame unfinished, run again"); return
    print("frame users:", frame["total_users"], "slices:", len(frame["leaves"]))
    ps, pr = RAW / f"{a.batch}_draws.jsonl", RAW / f"{a.batch}_repos.jsonl"
    draws, repos = load_jsonl(ps), load_jsonl(pr)
    done, owners, before = {r["draw"] for r in repos}, {r["owner_id"] for r in repos}, len(repos)
    failed = {r["draw"] for r in draws if r["status"] == "detail_missing"}
    while len(repos) < a.target and not out_of_time():
        todo = [d for d in draws if d["status"] == "selected" and d["draw"] not in done | failed and d["owner_id"] not in owners]
        if not todo:
            nxt = max([d["draw"] for d in draws], default=a.start_draw - 1) + 1
            new = sample_users(frame, list(range(nxt, nxt + 3)))
            append(ps, new); draws += new
            time.sleep(0.5); continue
        rec = detail(todo[0], a.batch)
        if rec is None:
            append(ps, [{"draw": todo[0]["draw"], "status": "detail_missing", "sampled_at": now()}]); failed.add(todo[0]["draw"]); continue
        append(pr, [rec]); repos.append(rec); done.add(rec["draw"]); owners.add(rec["owner_id"])
        time.sleep(0.2)
    end = dt.datetime.now(dt.timezone(dt.timedelta(hours=6)))
    if len(repos) > before:
        with (ROOT / "docs" / "collection_log.csv").open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([f"{a.batch}-{started:%Y%m%d-%H%M%S}", f"{started:%Y-%m-%d}", f"{started:%H:%M:%S}",
                f"{end:%H:%M:%S}", "collect.py", "GitHub GraphQL API", VERSION, len(repos) - before,
                f"batch={a.batch}; total so far {len(repos)}/{a.target}; seed={SEED}; times UTC+6"])
    print(f"{a.batch}: {len(repos)}/{a.target} repos, {len(draws)} users drawn")


if __name__ == "__main__":
    main()
