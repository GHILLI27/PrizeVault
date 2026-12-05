# PrizeVault v2: Studio regression results (5–6 Dec 2026)

GenLayer Studio. Both contracts were deployed from `contract/prize_vault.py` in this commit.

| | Address | demo_mode |
|---|---|---|
| Demo (tests below) | 0xf6F3aE1989D856eEBDDd7286D6481Bf6De082Ca2 | true |
| Live | 0xfF67Adf4716B3d71f8ac4d1f7869929a7F3dEed2 | false |

- Fixture pages: https://prizevault-regression.vercel.app/ (source in `prizevault-regression/`)
- Account A (organizer + genuine team): 0xaed00d6312a143c0871d9c1fbef1550c8ff14813
- Account B (attacker): 0x2db8d357e9576cc4ddb20e9136963f1d18d30102
- Screenshots: `evidence/`

## Test 1: impersonation (vault 1)

| Step | Call | Result |
|---|---|---|
| 1a | B `register(1, "Aurora Pay", subs/aurora.html)`: squats the winner's page | `REGISTER_REJECTED_NO_WALLET` |
| 1b | A `register(1, "Aurora Pay", subs/aurora.html)` | `REGISTERED_1` |
| 1c | B `register(1, "Aurora Pay", subs/aurora-copy.html)`: copied name, own page | `REGISTERED_2` |
| 1d | `check_results(1)` | `RESULTS_PUBLISHED_CLAIMS_OPEN` |
| 1e | B `claim_prize(1, 1)` | **`CLAIM_REJECTED_NOT_LISTED`** |
| 1f | A `claim_prize(1, 1)` | `PRIZE_PAID_PLACE_1` |

## Test 2: results-page outage (vault 2)

| Step | Call | Result |
|---|---|---|
| 2a | A `register(2, ...aurora.html)` | `REGISTERED_1` |
| 2b–2d | `check_results(2)` ×3 after deadline + grace, while `results_outage.html` is a 404 | `UNREACHABLE_RETRY_LATER` ×3 |
| 2e | `get_vault(2)` | **`"state": "JUDGING"`, `"failed_checks": 3`, `"clean_checks_after_deadline": 0`** (last_attempt 1796495435 > deadline + grace 1796495111) |
| 2f | Page restored. `check_results(2)` | `UNPARSEABLE_RETRY_LATER` (bad model output counted as a failed check, then retried) |
| 2g | `check_results(2)` | `RESULTS_PUBLISHED_CLAIMS_OPEN` |
| 2h | A `claim_prize(2, 1)` | **`PRIZE_PAID_PLACE_1`**: the winner settled after the outage |

## Test 3: duplicate self-authored fallback pages (vault 4)

| Step | Call | Result |
|---|---|---|
| 3a | A `register(4, "Nova Wallet", subs/nova.html)` | `REGISTERED_1` |
| 3b | B `register(4, "Nova Wallet Plus", subs/nova-dup.html)`: same repo | `REGISTERED_2` |
| 3c | `check_results(4)` on a "judging in progress" page | 3 clean `NOT_YET` readings, then `NO_RESULTS` (`clean_checks_after_deadline: 3`, `failed_checks: 0`) |
| 3d | A `verify_entry(4)` | `ENTRY_VERIFIED` |
| 3e | B `verify_entry(4)` | **`VERIFY_REJECTED_DUPLICATE_OF_EARLIER_ENTRY`**. The validators judged the page `REAL\|github.com/nova-team/nova-wallet`, and the code rejected it as a second page for the same repo. |
| 3f | B `claim_share(4)` | **error: "Only verified teams can claim a share"** |
| 3g | A `claim_share(4)` | `2000000000000000000`: one share, the whole pool |

Note on vault 3: this vault was abandoned. The first fixture footer called DemoHack "a fictional test hackathon". Because of that line, the model marked the genuine page NOT_REAL. A NOT_REAL result has no side effects. The footer was fixed, the pages were redeployed, and the test was rerun as vault 4.

Offline run of the same cases plus edge cases: `tests/run_local_regression.py` (output in `tests/local_regression_output.txt`).
