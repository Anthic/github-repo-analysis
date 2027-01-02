# Permissions and anonymisation

## Source terms
GitHub Acceptable Use Policies, section 7: researchers may use public, non-personal
information if resulting publications are open access. Read on 2026-12-29; read again
before release. https://docs.github.com/en/site-policy/acceptable-use-policies

## Consent
Owners of the 1,500 sampled repositories were not contacted. Repositories offered by
friends, if any, need consent = yes in data/raw/friends/friend_repos.xlsx.

Text for friends: "Our group is building a dataset for a Data Mining course. May we
include public facts about this repository, such as size, language and commit times?
Your name and link will not be in the public copy. You can ask us to remove it."

## What is stored
| Data | Private raw files | Public copy |
|---|---|---|
| Names, emails, README text | not stored | not stored |
| Username, link, GitHub IDs | yes | removed |
| Exact commit times | yes | removed; only shares |
| Followers and repository count of the owner | exact | bands |
| Record ID | R0001 and so on | new random ID |

Remaining risk: a repository might be recognised from a combination of values.
