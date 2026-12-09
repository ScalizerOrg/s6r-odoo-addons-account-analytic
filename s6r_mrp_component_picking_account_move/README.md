# Scalizer MRP Component Picking Account Move

Journal entry taking the MTS components out of the stock when their picking is validated.

## Features

- New _Exclude from Valuation_ option on the internal locations (e.g. _WH/Pre-Production_): the products stored there
  are no longer part of the inventory valuation, so the stock closing does not put them back in stock.
- Validating a picking towards such a location (e.g. _Pick Components_) creates and posts one journal entry per
  picking (a backorder gets its own entry):
  - debit of the stock variation account of the product category (e.g. 60331), quantity × average cost, with the
    analytic distribution of the manufacturing order;
  - credit of the stock valuation account of the product category (e.g. 31), without analytic distribution;
  - journal of the product category, else the inventory valuation journal of the accounting settings;
  - reference: picking / manufacturing order / project.
- A return from this location creates the reverse entry, at the cost of the original move.
- Moves supplied on order (MTO), consumables and moves without value are ignored.
- The entry is created as superuser: the stock user needs no accounting rights.
- A missing stock valuation or variation account blocks the validation.
- _Journal Entries_ smart button on the picking.

## Usage

1. In the accounting settings, set the inventory valuation journal and the stock variation account of the stock
   valuation account.
2. On _WH/Pre-Production_, check _Exclude from Valuation_.
3. On the _Pick Components_ operation type, uncheck _Analytic Costs_: the journal entry already carries the analytic
   distribution.
4. Validate the component picking of a manufacturing order: the journal entry is posted and available from the
   _Journal Entries_ smart button.

## Authors

- Scalizer

## Maintainers

This module is maintained by [Scalizer](https://www.scalizer.fr).

![Scalizer](./static/description/logo.png)
