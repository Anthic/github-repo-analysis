"""Collect repositories that friends offered, as a second and separate source.

1. Fill data/raw/friends/friend_repos.xlsx: one public repository per friend, consent = yes.
2. python src/collect_friends.py --check     test the links, save nothing
3. python src/collect_friends.py             save data/raw/friends/friends_repos.jsonl

These rows are a convenience sample. They carry source = friend_referral and are
never counted as part of the random sample.
"""
import argparse, csv, datetime as dt, re
import pandas as pd
import collect as c

FOLDER = c.RAW / "friends"
Q = """query($o:String!,$n:String!){repository(owner:$o,name:$n){id databaseId isPrivate isFork isEmpty nameWithOwner
 owner{...on User{databaseId createdAt repositories(privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){totalCount}}}}}"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    bd = dt.timezone(dt.timedelta(hours=6)); started = dt.datetime.now(bd)
    sheet = pd.read_excel(FOLDER / "friend_repos.xlsx", dtype=str).dropna(subset=["repo_url"])
    out = FOLDER / "friends_repos.jsonl"
    old = c.load_jsonl(out)
    owners = {r["owner_id"] for r in c.load_jsonl(c.RAW / "main/main_repos.jsonl") + old}
    saved = 0
    for i, s in enumerate(sheet.to_dict("records"), 1):
        m = re.match(r"https?://github\.com/([^/\s]+)/([^/\s?#]+)", s["repo_url"].strip())
        why = None
        if not m:
            why = "not a repository link"
        elif str(s.get("consent")).strip().lower() != "yes":
            why = "no consent recorded"
        else:
            try:
                r = c.gql(Q, {"o": m[1], "n": m[2].removesuffix(".git")}, tries=2)["repository"]
            except RuntimeError:
                r = None
            if not r: why = "not found or not public"
            elif r["isPrivate"] or r["isFork"] or r["isEmpty"]: why = "private, fork or empty"
            elif not r["owner"].get("databaseId"): why = "owned by an organisation"
            elif r["owner"]["databaseId"] in owners: why = "owner already in the dataset"
        if why:
            print(f"row {i}: skipped, {why}"); continue
        owners.add(r["owner"]["databaseId"])
        print(f"row {i}: ok")
        if a.check:
            continue
        rec = c.detail({"draw": None, "repo_node": r["id"], "repo_id": r["databaseId"], "repo": r["nameWithOwner"],
                        "owner_id": r["owner"]["databaseId"], "owner_created_at": r["owner"]["createdAt"],
                        "owner_public_repos": r["owner"]["repositories"]["totalCount"]}, "friends")
        rec.update(source="friend_referral", referred_by=s.get("friend_code"), consent="yes", link_received_on=s.get("date_received"), link_received_by=s.get("collected_by"))
        c.append(out, [rec]); saved += 1
    if saved:
        end = dt.datetime.now(bd)
        with (c.ROOT / "docs/collection_log.csv").open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([f"friends-{started:%Y%m%d-%H%M%S}", f"{started:%Y-%m-%d}", f"{started:%H:%M:%S}", f"{end:%H:%M:%S}",
                "collect_friends.py", "links from friends, details from GitHub GraphQL API", c.VERSION, saved, "convenience sample, not part of the random sample; times UTC+6"])
    print("saved", saved)


if __name__ == "__main__":
    main()
