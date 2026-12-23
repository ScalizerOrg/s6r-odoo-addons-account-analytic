# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html).

from odoo import models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _prepare_procurement_values(self):
        """Pass the analytic distribution of the line to the delivery moves.

        ``stock_analytic`` adds the field to the custom move fields of the stock rules, so the delivery moves take it
        from the procurement values, then pass it to their own procurements (e.g. the purchase request of an MTO
        product).
        """
        values = super()._prepare_procurement_values()
        if self.analytic_distribution:
            values["analytic_distribution"] = self.analytic_distribution
        return values
