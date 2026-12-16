# What `scripts/check_cpe.py` catches

Written by `mutations.py`: each fault is made in a copy of the data, and the checker must fail and name it.

| Fault | Expected | Seen |
|---|---|---|
| nothing changed | passes | yes |
| index entries out of order | fails: `not sorted by slug` | yes |
| a slug listed twice | fails: `is listed 2 times` | yes |
| a file the index does not list | fails: `is not in index.json` | yes |
| a listed file missing | fails: `which has no file` | yes |
| a file holding another slug | fails: `slug is bash` | yes |
| an unknown field in a pair | fails: `pair fields` | yes |
| a pair without its title evidence | fails: `pair fields` | yes |
| an entry with no pairs | fails: `no pairs` | yes |
| a pair listed twice in an entry | fails: `is listed twice` | yes |
| a vendor that is not a CPE component | fails: `does not form a CPE 2.3 name` | yes |
| a pair NVD's dictionary lacks (0 entries) | fails: `can only ever match nothing` | yes |
| a count that differs from its evidence | fails: `dictionary entries, but` | yes |
| an observation date that is not a date | fails: `not a YYYY-MM-DD date` | yes |
| an evidence file that is not committed | fails: `is not a committed file` | yes |
| a shared pair recorded two ways | fails: `is recorded differently` | yes |
| a product with no title query | fails: `title query` | yes |
| a measured vendor replaced by the name | fails: `is the component name` | yes |
| a vulnerability field | fails: `holds a vulnerability field` | yes |
| an advisory identifier | fails: `holds an advisory identifier` | yes |
| an entry for a rejected name | fails: `ninja is a rejected name` | yes |
| a library named for another's slug | fails: `zlib is a name of curl` | yes |
| a library named for a cpe/ slug | fails: `bash is a name of curl` | yes |

22 faults, 22 caught; the unchanged data passes.
