# Progress and test record

## After an outside review, 31 December 2026

| Topic | Result |
|---|---|
| Live page | GitHub Pages is on: https://avi0790.github.io/late-by-promise/ |
| Choice of days | The three stages (chosen early, chosen in hindsight, confirmed) are told apart |
| No good choice | The build stops with "No eligible policy" in place of taking the largest number |
| 15 January to 28 February 2018 | In every table, with the choice repeated without it |
| Days only in bad weeks | Scored with an alarm that needs no model |

## Round three: final review, 31 December 2026

| Topic | Result |
|---|---|
| Baseline | Version 2 checked before any change: 133 tests passed, and GitHub Actions had passed on `main` |
| Recommendation | One register of rules (`src/registry.py`). The recommendation changed from the model to 3 added days |
| Stronger comparison | 1, 2, 3 and 5 added days and days by state, on the same orders |
| Period | All eleven months in place of five |
| Reliability and speed | Table of labels before and after, checked against the late rates |
| Decision view, simulator | Limits with reasons, break-even points, a map of when it pays |
| Regions | Length of extensions, caps, and where to try the model |
| Experiments | Everyone who saw a date is counted, orders of one customer are linked, planned looks |
| Claims | Every main statement classified in `claims-audit.md` |
| Brief | Two pages, made from the results |

## Test record

| Check | Result |
|---|---|
| Fresh clone, empty database, new download, `make all` | Passed in 7 minutes 46 seconds |
| Rebuilt files against the committed ones | All numbers and documents match. One display flag was out of date and was corrected |
| `make lint` | Passed |
| `make test` | 264 passed, 0 failed, 0 skipped |
| Accessibility scan (axe, WCAG A and AA) | No findings in six views at three sizes, after tables were made reachable by keyboard |

## GitHub Actions

Version 2 passed on GitHub on 31 December 2026, for the pull request and on `main`. Its first run failed: library versions were not fixed, and two tied sellers changed places. Both were corrected. For this round, see the checks on its pull request.

## Not done

- No person other than the author has tested the page. `user-test.md` is ready for that.
- The accessibility scan is automatic. Nobody has used the page with a screen reader.
- No experiment has been carried out, and no rule has run on live orders.
