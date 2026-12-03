---
id: kb_6a3d95f0
collection: internal
type: decision
title: Why we don't quote by phone
description: The reasons behind the no-quote-without-survey rule and when to revisit it
owner: alex@example.com
status: valid
valid_from: 2026-12-01
review_by: 2027-06-01
access: [team]
language: en
valid_until: null
source: null
---
## Decision
We never give a binding price by phone, email or chat. Agents and staff may share list prices from data/prices.csv, but every binding quote follows a site survey. Decided by Alex Moore in 2026 (fictional).

## Why
Phone quotes were often wrong: radiators, the electricity supply and the outdoor unit position change both the model and the price. Wrong quotes cost more in cancelled jobs and reworked installations than the survey visit costs, and the target margin in data/facts.csv cannot survive a wrong quote. Customers also trust a fixed written quote more than a range.

## When to revisit
If remote heat-loss tools become accurate enough that fewer than one in ten surveys changes the model or the quote.
