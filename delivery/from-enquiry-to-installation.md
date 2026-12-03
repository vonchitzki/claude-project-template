---
id: kb_b65f84bd
collection: delivery
type: procedure
title: Sales process
description: Steps from first enquiry to a booked installation, and who does each one
owner: tom@example.com
status: valid
valid_from: 2026-12-01
review_by: 2027-03-01
access: [public, team]
language: en
valid_until: null
source: null
---
Use this to tell a customer what happens next, and to know who acts at each step.

## 1. Enquiry
1. Reply the same working day. Answer the question asked, using the cards in sales/questions/.
2. Ask three things: the type of home, the current heating, and the postcode (to check the service area in data/facts.csv).
3. Offer a site survey. No binding price before it.

## 2. Survey
1. Book the survey within the lead time in data/facts.csv (`survey_lead_time`).
2. The installer measures heat loss, checks radiators, pipework, the electricity supply and where the outdoor unit can go.
3. The customer gets a written quote; it stays valid for the period in data/facts.csv (`quote_validity`).

## 3. Installation
1. Once the quote is accepted, Tom Hale agrees the installation date.
2. The team fits, tests and commissions the system.
3. At handover the installer shows the controls and registers the warranty.

## 4. After installation
1. A follow-up call two weeks after handover.
2. A reminder for the annual service.
