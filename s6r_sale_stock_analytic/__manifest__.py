# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html).
{
    "name": "Scalizer Sale Stock Analytic",
    "version": "20.0.1.0.0",
    "author": "Scalizer",
    "website": "https://www.scalizer.fr",
    "summary": "Propagate the analytic distribution of the sale order lines to the deliveries",
    "sequence": 0,
    "license": "LGPL-3",
    "depends": ["sale_stock", "stock_analytic"],
    "category": "Generic Modules/Scalizer",
    "complexity": "easy",
    "description": """
Propagate the analytic distribution of the sale order lines to the delivery
moves generated at the confirmation of the order. The moves supplied on order
(MTO) pass it on to their replenishment (purchase request, request for
quotation, manufacturing order) through the procurement.
    """,
    "qweb": [],
    "demo": [],
    "images": ["static/description/icon.png"],
    "data": [],
    "auto_install": False,
    "installable": True,
    "application": False,
}
