# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

{
    "name": "Scalizer MRP Component Picking Account Move",
    "version": "20.0.1.0.0",
    "author": "Scalizer",
    "website": "https://www.scalizer.fr",
    "category": "Specific Modules/Scalizer",
    "summary": "Journal entry taking the MTS components out of the stock when their picking is validated",
    "sequence": 0,
    "license": "LGPL-3",
    "depends": ["s6r_project_mrp_stock_account", "stock_account"],
    "complexity": "easy",
    "description": """
Book the cost of the components picked for a manufacturing order.
An internal location (e.g. the pre-production) can be excluded from the
inventory valuation. Validating a picking towards such a location creates and
posts a journal entry: the stock variation account is debited with the
analytic distribution of the manufacturing order, the stock valuation account
is credited. A return from this location creates the reverse entry. Moves
supplied on order (MTO), consumables and moves without value are ignored.
    """,
    "qweb": [],
    "demo": [],
    "images": ["static/description/icon.png"],
    "data": [
        # Views
        "views/stock_location_views.xml",
        "views/stock_picking_views.xml",
    ],
    "auto_install": False,
    "installable": True,
    "application": False,
}
