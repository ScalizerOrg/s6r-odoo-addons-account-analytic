# Scalizer MRP Stock Analytic Child MO

Carry the analytic distribution of a manufacturing order to its child orders.

## Features

- A manufacturing order created by a procurement (e.g. a sub-assembly manufactured on order) gets the analytic
  distribution of the stock move at the origin of the need, set by `stock_analytic`. Its component moves, its own child
  orders and its purchases on order get it in turn.
- The analytic distribution is only carried when the child orders are created: changing the analytic distribution of a
  manufacturing order afterwards does not update its child orders.

`mrp_analytic_child_mo` (OCA, 14.0) did the same with the analytic account of the order. It was not migrated after the
analytic distributions (16.0).

## Usage

1. Set the routes _Replenish on Order (MTO)_ and _Manufacture_ on the sub-assemblies.
2. Create a manufacturing order of the finished product, set its analytic distribution **before** confirming it.
3. Confirm it: the child manufacturing orders get the same analytic distribution.

## Known issues / Roadmap

- The analytic distribution set or changed on a manufacturing order after its confirmation is not carried to the child
  orders already created, nor to their purchases: change it on each child order if needed.
- When the procurement is merged into an existing manufacturing order, this order keeps its analytic distribution.

## Authors

- Scalizer

## Maintainers

This module is maintained by [Scalizer](https://www.scalizer.fr).

![Scalizer](./static/description/logo.png)
