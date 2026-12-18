# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

{
    "name": "Scalizer MRP Stock Analytic Child MO",
    "version": "20.0.1.0.0",
    "author": "Scalizer",
    "website": "https://www.scalizer.fr",
    "category": "Specific Modules/Scalizer",
    "summary": "Carry the analytic distribution of a manufacturing order to its child orders",
    "sequence": 0,
    "license": "LGPL-3",
    "depends": ["mrp_stock_analytic"],
    "complexity": "easy",
    "description": """
Carry the analytic distribution of a manufacturing order to its child
manufacturing orders (sub-assemblies manufactured on order), when they are
created: a manufacturing order created by a procurement gets the analytic
distribution of the stock move at the origin of the need.
Changing the analytic distribution of a manufacturing order afterwards does
not update its child orders.
    """,
    "qweb": [],
    "demo": [],
    "images": ["static/description/icon.png"],
    "data": [],
    "auto_install": False,
    "installable": True,
    "application": False,
}
