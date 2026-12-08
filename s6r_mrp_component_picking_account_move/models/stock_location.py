# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import fields, models
from odoo.fields import Domain


class StockLocation(models.Model):
    _inherit = "stock.location"

    exclude_from_valuation = fields.Boolean(
        string="Exclude from Valuation",
        help="The products moved to this internal location leave the inventory valuation: validating the move "
        "creates a journal entry booking their cost on the stock variation account.",
    )

    def _should_be_valued(self):
        """Do not value the products stored in a location excluded from the valuation."""
        return super()._should_be_valued() and not self.exclude_from_valuation

    def _search_is_valued(self, operator, value):
        """Do not value the products stored in a location excluded from the valuation."""
        domain = Domain(super()._search_is_valued(operator, value))
        if (operator == "=" and value) or (operator == "!=" and not value):
            return domain & Domain("exclude_from_valuation", "=", False)
        return domain | Domain("exclude_from_valuation", "=", True)
