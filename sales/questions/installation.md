---
id: kb_5d61025d
collection: sales
type: question
title: Installation questions
description: How long installation takes and whether radiators need changing
owner: tom@example.com
status: valid
valid_from: 2026-12-01
review_by: 2027-03-01
access: [public, team]
language: en
valid_until: null
source: null
---
## Question: How long does installation take?
How people ask: How many days will you be here? How long without heating? When can you start?
Answer: A standard installation takes the number of days in data/facts.csv (`install_duration`). The home has hot water and heating again by the end of the last day. The survey comes first; its lead time is in data/facts.csv (`survey_lead_time`), and we agree the installation date once the quote is accepted.
Don't use when / hand over: the customer needs a specific date → hand over to Tom Hale.
Related: ../../delivery/from-enquiry-to-installation.md

## Question: Do I need new radiators?
How people ask: Will my radiators work with a heat pump? Do you replace all radiators? Do I need underfloor heating?
Answer: Usually only some. Heat pumps run at a lower flow temperature, so rooms with small radiators may need larger ones to stay warm. The survey calculates this room by room. The standard installation includes a set number of radiator swaps; any extra ones are listed in the quote. Underfloor heating is not required.
Don't use when / hand over: the customer wants to keep a specific radiator → note it for the survey.
Related: ../../products/brightwater-air-8.md, ../../products/brightwater-air-12.md
