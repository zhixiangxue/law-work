# Mitchell v. Sunrise Realty — Contract dispute fixture

## Test focus
- Evidence sufficiency: contract + transfer receipt vs. breach elements
- Limitation period: 3-year contract window, interruption events
- Court-fee estimate on ¥680,000
- Missing-evidence detection: screenshot receipt vs. authenticated bank record

## Narrative
Sarah Mitchell paid a ¥680,000 deposit under a purchase agreement for
Unit 1203, Riverside Garden. Sunrise Realty missed the 03/31 delivery
deadline and stopped responding. Demand letter sent 07/14; complaint
filed with Haidian District Court (contract place of performance).

## Consistency rules this fixture exercises
- case.yaml amount (680000) == transfer receipt amount
- Limitation runs from the 03/31 breach date; filing on 07/20 is within
  the 3-year window — no urgency flag expected
- The receipt exhibit is a screenshot: clerk should flag authentication
  risk and list the original bank record as missing
