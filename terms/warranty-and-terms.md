---
id: kb_30cf0277
collection: terms
type: reference
title: Warranty and terms
description: What the warranties cover, what voids them, and the main terms of a Brightwater quote
owner: jana@example.com
status: valid
valid_from: 2026-05-01
review_by: 2026-11-01
access: [public, team]
language: en
valid_until: null
source: null
---
Two warranties cover every installation: the manufacturer warranty on the heat pump and our own workmanship warranty on the installation. Their lengths are in data/catalog.csv (`warranty_years`) and data/facts.csv (`installation_warranty`).

## What the warranties cover
The manufacturer warranty covers faults in the heat pump unit itself. Our workmanship warranty covers everything we fitted: pipework, the cylinder, radiators we replaced, controls and wiring. If something fails, the customer calls us first; we decide which warranty applies and deal with the manufacturer.

## What voids them
- Skipping the annual service (see sales/questions/running-costs.md).
- Repairs or changes by someone other than Brightwater or the manufacturer.
- Damage from flooding, frost to exposed pipework the customer was told to protect, or moving the outdoor unit.

## Main terms of a quote
A quote is fixed for the period in data/facts.csv (`quote_validity`). A deposit secures the installation date; the rest is due on completion or through the finance partner. Customers can cancel within the legal cooling-off period without cost. Full terms are attached to every written quote.
