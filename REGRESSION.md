# PrizeVault v2: steward fixes and regression cases

Source: `contract/prize_vault.py`. **Studio results, deployed addresses and transaction outputs: `STUDIO_RESULTS.md`.** Screenshots: `evidence/`.

## Fix 1: each claim is bound to one real submission and its wallet

| Old hole | v2 rule (code, not the model) |
|---|---|
| Copied winner name + own page claims the prize | `claim_prize` pays only if the results page **links to the claimer's exact registered submission URL** (code check `NOT_LISTED`) **and** the model's link list for that place contains that URL (`NOT_THIS_PLACE`). A matching name alone is not enough. |
| Squatting someone else's submission URL | `register` fetches the page; the caller's wallet **and** the project name must be on it (`REGISTER_REJECTED_NO_WALLET` / `NAME_NOT_ON_PAGE`). |
| Pages from anywhere | The organizer fixes `submission_prefix` (e.g. `https://devpost.com/software/`) and `gallery_url`. Project URLs must start with the prefix. URLs are canonicalised and unique per vault. |
| Wallet check off in demo | The wallet must be on the submission page in **both** demo and live mode. |
| Duplicate self-authored pages each take a fallback share | `verify_entry` needs the submission to be linked from the official **gallery** (`NOT_IN_GALLERY`), show the wallet, and link a code repo (`NO_REPO`). Shares are **one per repo**. If several entries point to the same repo, only the **earliest registered** entry keeps the share, whatever order they verify in. Later ones are marked `dup_of` and `claim_share` refuses them. |

## Fix 2: outages stay retryable

| Old hole | v2 rule |
|---|---|
| 3 failed checks (404 / down / bad JSON) activated NO_RESULTS | `check_results` sorts each reading as `PUBLISHED`, `NOT_YET`, or failed (`UNREACHABLE`, `INVALID_PAGE`, `UNPARSEABLE`). Failed readings only raise `failed_checks`. NO_RESULTS needs **3 clean `NOT_YET` readings after the results deadline**, and the grace period must be over. |
| Results page down during the claim window = winner loses | If a claim or verify sees an unreachable, invalid or unparseable page, it returns `*_RETRY_LATER_*` and pushes `claim_end` forward (demo: 10 minutes, live: 3 days). The total extension is capped at one more claim window. |
| Model output not validated | The JSON must hold the exact keys with boolean values. Anything else counts as `UNPARSEABLE`, which is a failed reading and is retried. |

## Regression cases (Studio, demo contract)

| # | Case | Expected |
|---|---|---|
| 1a | Attacker registers the winner's submission URL | `REGISTER_REJECTED_NO_WALLET` |
| 1c | Attacker registers own page with the copied winner name | `REGISTERED_2` (allowed, but it cannot win) |
| 1e | Attacker claims 1st place with the copied name | `CLAIM_REJECTED_NOT_LISTED` |
| 1f | Real winner claims 1st place | `PRIZE_PAID_PLACE_1` |
| 2b–2d | Results page is a 404, checked 3 times after deadline + grace | `INVALID_PAGE_RETRY_LATER` / `UNREACHABLE_RETRY_LATER` |
| 2e | Vault state after those checks | `JUDGING`, `failed_checks 3`, `clean_checks_after_deadline 0` |
| 2f–2g | Page comes back, then the winner claims | `RESULTS_PUBLISHED_CLAIMS_OPEN`, then `PRIZE_PAID_PLACE_1` |
| 3c | Clean "judging in progress" page | `NOT_YET 1/3`, `2/3`, then `NO_RESULTS_VERIFY_ENTRIES` |
| 3d–3e | Earlier entry verifies, then the duplicate page (same repo) verifies | `ENTRY_VERIFIED`, then `VERIFY_REJECTED_DUPLICATE_OF_EARLIER_ENTRY`. The offline test also covers the reverse order. |
| 3i | Duplicate claims a share | Rejected |
| 3j | Real entry claims a share | The whole pool (one share) |

The fixture pages are in `prizevault-regression/`. "DemoHack 2026" is a fictional hackathon.

## Offline run

`python tests/run_local_regression.py` runs the same cases against the contract with a mocked SDK. It also covers a network outage, garbled model output, the claim-window cap during a long outage, a name that is not on the page, and a submission missing from the gallery. Output: `tests/local_regression_output.txt`.
