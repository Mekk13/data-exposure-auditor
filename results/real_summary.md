# Real data summary

Aggregate numbers only. No documents, links or personal data are stored here.

Pre-GDPR PDFs checked: 4867

## Coverage

| step | count | out of | share | 95% CI |
|---|---|---|---|---|
| still online | 1335 | 4867 | 27.4% | 26.2% - 28.7% |
| text could be read | 571 | 1335 | 42.8% | 40.1% - 45.4% |
| contains personal data | 461 | 571 | 80.7% | 77.3% - 83.8% |

## Hypothesis

Among exposed pre-GDPR documents that contain personal data, the share labelled sensitive:

| group | sensitive | with personal data | share | 95% CI |
|---|---|---|---|---|
| all | 102 | 461 | 22.1% | 18.6% - 26.1% |

## By institution type

| institution_type | sensitive | with personal data | share | 95% CI |
|---|---|---|---|---|
| hospital | 33 | 40 | 82.5% | 68.0% - 91.3% |
| results_portal | 0 | 8 | 0.0% | 0.0% - 32.4% |
| school | 18 | 167 | 10.8% | 6.9% - 16.4% |
| town_hall | 51 | 246 | 20.7% | 16.1% - 26.2% |

## By city size

| city_size | sensitive | with personal data | share | 95% CI |
|---|---|---|---|---|
| large | 61 | 269 | 22.7% | 18.1% - 28.0% |
| medium | 41 | 192 | 21.4% | 16.1% - 27.7% |

## Categories found

| category | documents | share of readable |
|---|---|---|
| cnp | 1 | 0.2% |
| health | 101 | 17.7% |
| names | 402 | 70.4% |
| email | 119 | 20.8% |
| phone | 105 | 18.4% |
| birthdate | 13 | 2.3% |

## Detector check on 50 manually labelled documents

| category | tp | fp | fn | precision | recall | f1 |
|---|---|---|---|---|---|---|
| cnp | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |
| health | 0 | 9 | 0 | 0.000 | 0.000 | 0.000 |
| names | 6 | 25 | 0 | 0.194 | 1.000 | 0.324 |
| email | 1 | 8 | 0 | 0.111 | 1.000 | 0.200 |
| phone | 1 | 8 | 0 | 0.111 | 1.000 | 0.200 |
| birthdate | 0 | 2 | 0 | 0.000 | 0.000 | 0.000 |
| sensitive | 0 | 9 | 0 | 0.000 | 0.000 | 0.000 |

## Detector check on 26 targeted documents

Chosen because the auditor marked them sensitive or their link looks like a list of people.
Only precision is meaningful here, recall is not.

| category | tp | fp | fn | precision | recall | f1 |
|---|---|---|---|---|---|---|
| cnp | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |
| health | 0 | 15 | 0 | 0.000 | 0.000 | 0.000 |
| names | 7 | 11 | 2 | 0.389 | 0.778 | 0.519 |
| email | 0 | 4 | 0 | 0.000 | 0.000 | 0.000 |
| phone | 0 | 7 | 0 | 0.000 | 0.000 | 0.000 |
| birthdate | 0 | 2 | 0 | 0.000 | 0.000 | 0.000 |
| sensitive | 0 | 15 | 0 | 0.000 | 0.000 | 0.000 |

## CNP check

Every document the auditor flagged with a CNP was opened and checked by hand.

| flagged by the auditor | confirmed by hand |
|---|---|
| 1 | 1 |
