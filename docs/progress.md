# Progress and test record

Branch `analytics-upgrade`, 30 December 2026.

## Done

| Phase | Result |
|---|---|
| Audit and baseline | Version 1 rebuilt with no differences and 20 of 20 tests passing, before any change |
| Data and SQL | One table per order, one per seller and order. August 2018 left out. Strict JSON |
| Promise rules | Settings frozen on 1 March 2018, final test on March to July 2018 |
| Disruption and regions | March 2018, weekly monitor, routes, distance, states |
| Sellers and customers | Later check of flagged sellers, survey timing, five repeat-purchase definitions, survival model |
| Business | Two experiment plans, scenario simulator |
| Page | Five views, checked at 1280, 820 and 390 pixels |
| Documents | Memo, audit, methodology, requirements, experiment plan, data report |

## Test record

| Check | Result |
|---|---|
| Fresh clone, empty database, new download, `make all` | Passed in 5 minutes 17 seconds |
| Rebuilt results and documents against the committed ones | Match |
| `make lint` | Passed |
| `make test` | 133 passed, 0 failed, 0 skipped |

An earlier attempt at the fresh rebuild hung: a new database had no table statistics. Fixed in `sql/01_clean.sql`.

## Not done

- GitHub Actions has not run on this branch. The workflow file was changed, so watch its first run.
- No user has tested the page. The acceptance tests in the requirements are a plan.
- No screen reader test. Keyboard use of the tabs, map and slider is tested.
- The final test months were seen before. New orders are needed for a clean test.
- No experiment has been carried out.
