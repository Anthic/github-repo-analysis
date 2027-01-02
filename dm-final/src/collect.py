"""Collect a random sample of public GitHub repositories owned by users whose
profile location mentions Bangladesh. One repository per owner.

Steps (each one resumes where it stopped):
  frame   split account-creation dates until every slice has <= 1000 users
  sample  draw users uniformly at random from the frame, pick one repo each
  detail  fetch repository metadata and recent commit times

Usage:
  python src/collect.py --batch main --target 1500 --seed-draws data/raw/pilot/pilot_draws.jsonl
Token: GITHUB_API in dm-final/.env. Standard library only.
No names, emails or README text are written to disk.
"""
import argparse, base64, csv, datetime as dt, json, os, random, re, sys, time
import urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "2.0"
# 1.1: smaller user requests (10 -> 3, split on failure); sampling rule unchanged
# 2.0: adds commit times across the owner's repositories, extra counts, real nulls
#      for absent values, parallel requests; sampling rule unchanged
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SEED = 20261229
COMMIT_CAP = 100
OWNER_REPO_CAP = 20
WORKERS = 8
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
 repositoryTopics(first:20){totalCount} watchers{totalCount} hasWikiEnabled
 closedIssues:issues(states:CLOSED){totalCount}
 branches:refs(refPrefix:"refs/heads/"){totalCount} tags:refs(refPrefix:"refs/tags/"){totalCount}
 owner{id ...on User{followers{totalCount} following{totalCount}}}
 root:object(expression:"HEAD:"){...on Tree{entries{name type}}}
 wf:object(expression:"HEAD:.github/workflows"){...on Tree{entries{name}}}
 %s
 defaultBranchRef{target{...on Commit{history(first:%d){totalCount nodes{
   committedDate parents{totalCount} author{date user{id}}}}}}}
}}}""" % (" ".join(f'r{i}:object(expression:"HEAD:{n}"){{...on Blob{{text byteSize isTruncated}}}}'
                   for i, n in enumerate(README_NAMES)), COMMIT_CAP)


OWNER_COMMITS = """query($r:ID!,$o:ID!){node(id:$r){...on Repository{owner{...on User{
 repositories(first:%d,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER,orderBy:{field:PUSHED_AT,direction:DESC}){
  nodes{databaseId defaultBranchRef{target{...on Commit{history(first:100,author:{id:$o}){totalCount nodes{author{date}}}}}}}}}}}}}"""


def owner_commits(repo_node, owner_node):
    """Commit times by the owner across their most recently pushed repositories. None = could not be fetched."""
    for cap in (OWNER_REPO_CAP, 10, 4):
        try:
            d = gql(OWNER_COMMITS % cap, {"r": repo_node, "o": owner_node}, tries=2)
            nodes = d["node"]["owner"]["repositories"]["nodes"]
        except (RuntimeError, KeyError, TypeError):
            continue
        times = []
        for n in nodes:
            h = ((n.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {"nodes": []}
            times += [{"repo_id": n["databaseId"], "author_date": c["author"]["date"]} for c in h["nodes"]]
        return {"repos_scanned": len(nodes), "repo_cap": cap, "commits": times}
    return None


def words(t):
    return len(re.findall(r"\w+", t))


def detail(row, batch):
    r = gql(DETAIL, {"id": row["repo_node"]})["node"]
    if not r:
        return None
    readme = next((r[f"r{i}"] for i in range(len(README_NAMES)) if r.get(f"r{i}")), None)
    text = (readme or {}).get("text")
    hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {"totalCount": 0, "nodes": []}
    owner = r["owner"]["id"]
    commits, authors = [], set()
    for c in hist["nodes"]:
        uid = ((c.get("author") or {}).get("user") or {}).get("id")
        authors.add(uid or "unlinked")
        commits.append({"author_date": (c.get("author") or {}).get("date"), "committed_date": c["committedDate"],
                        "by": "owner" if uid == owner else ("unlinked" if uid is None else "other"),
                        "parents": c["parents"]["totalCount"]})
    root = r.get("root")
    entries = [e["name"] for e in (root or {}).get("entries", [])]
    desc = (r["description"] or "").strip()
    oc = owner_commits(row["repo_node"], owner)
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
            "root_entries": len(entries) if root else None,
            "watchers": r["watchers"]["totalCount"], "has_wiki_enabled": r["hasWikiEnabled"],
            "closed_issues": r["closedIssues"]["totalCount"],
            "branches": (r["branches"] or {}).get("totalCount"), "tags": (r["tags"] or {}).get("totalCount"),
            "owner_followers": (r["owner"].get("followers") or {}).get("totalCount"),
            "owner_following": (r["owner"].get("following") or {}).get("totalCount"),
            "description_words": words(desc) if desc else None,
            "has_readme": readme is not None or any(e.lower().startswith("readme") for e in entries),
            "readme_words": words(text) if text is not None else None, "readme_bytes": (readme or {}).get("byteSize"),
            "has_ci": bool((r.get("wf") or {}).get("entries")),
            "has_tests": any(re.fullmatch(r"(tests?|__tests__|spec|e2e|cypress)", e.lower()) for e in entries) if root else None,
            "commit_count": hist["totalCount"], "commits_fetched": len(commits),
            "distinct_authors_fetched": len(authors), "commits": commits,
            "owner_activity": oc}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--target", type=int, required=True)
    ap.add_argument("--seed-draws", help="reuse the draws of an earlier batch as the start of this one")
    ap.add_argument("--max-seconds", type=int, default=10 ** 9)
    a = ap.parse_args()
    bd = dt.timezone(dt.timedelta(hours=6))
    t0, started = time.time(), dt.datetime.now(bd)
    out_of_time = lambda: time.time() - t0 > a.max_seconds
    folder = RAW / a.batch
    folder.mkdir(parents=True, exist_ok=True)
    frame = build_frame(RAW / "frame.json", RAW / "frame_partial.json", out_of_time)
    if not frame:
        print("frame unfinished, run again"); return
    ps, pr = folder / f"{a.batch}_draws.jsonl", folder / f"{a.batch}_repos.jsonl"
    if a.seed_draws and not ps.exists():
        append(ps, load_jsonl(ROOT / a.seed_draws))
    draws, repos = load_jsonl(ps), load_jsonl(pr)
    before = len(repos)
    with ThreadPoolExecutor(WORKERS) as pool:
        while len(repos) < a.target and not out_of_time():
            done = {r["draw"] for r in repos} | {d["draw"] for d in draws if d["status"] == "detail_missing"}
            owners = {r["owner_id"] for r in repos}
            todo = [d for d in draws if d["status"] == "selected" and d["draw"] not in done and d["owner_id"] not in owners]
            if len(todo) < WORKERS:
                nxt = max([d["draw"] for d in draws], default=-1) + 1
                groups = [list(range(nxt + 3 * i, nxt + 3 * i + 3)) for i in range(WORKERS)]
                new = [r for g in pool.map(lambda g: sample_users(frame, g), groups) for r in g]
                append(ps, new); draws += new
                continue
            part = todo[:min(2 * WORKERS, a.target - len(repos))]
            for d, rec in zip(part, pool.map(lambda d: detail(d, a.batch), part)):
                if rec is None:
                    miss = {"draw": d["draw"], "status": "detail_missing", "sampled_at": now()}
                    append(ps, [miss]); draws.append(miss)
                else:
                    append(pr, [rec]); repos.append(rec)
    end = dt.datetime.now(bd)
    if len(repos) > before:
        with (ROOT / "docs" / "collection_log.csv").open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([f"{a.batch}-{started:%Y%m%d-%H%M%S}", f"{started:%Y-%m-%d}", f"{started:%H:%M:%S}",
                f"{end:%H:%M:%S}", "collect.py", "GitHub GraphQL API", VERSION, len(repos) - before,
                f"batch={a.batch}; total so far {len(repos)}/{a.target}; seed={SEED}; times UTC+6"])
    print(f"{a.batch}: {len(repos)}/{a.target} repos, {len({d['draw'] for d in draws})} users drawn", flush=True)


if __name__ == "__main__":
    main()
