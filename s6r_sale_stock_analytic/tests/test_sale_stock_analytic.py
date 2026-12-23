# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html).

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleStockAnalytic(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.customer = cls.env["res.partner"].create({"name": "Customer"})
        cls.product = cls.env["product.product"].create({"name": "Product", "is_storable": True})
        plan = cls.env["account.analytic.plan"].create({"name": "Plan"})
        analytic_a = cls.env["account.analytic.account"].create({"name": "Project A", "plan_id": plan.id})
        analytic_b = cls.env["account.analytic.account"].create({"name": "Project B", "plan_id": plan.id})
        cls.distribution = {str(analytic_a.id): 60.0, str(analytic_b.id): 40.0}

    def _confirm_order(self, analytic_distribution=False):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 2,
                            "analytic_distribution": analytic_distribution,
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        return order

    def test_delivery_with_analytic(self):
        """The delivery move takes the distribution of the sale line, with all its accounts."""
        order = self._confirm_order(self.distribution)
        self.assertEqual(order.picking_ids.move_ids.analytic_distribution, self.distribution)

    def test_delivery_in_two_steps(self):
        """The pick move takes the distribution of the sale line, and the ship move pushed from it keeps it."""
        self.warehouse.delivery_steps = "pick_ship"
        self.env["stock.quant"]._update_available_quantity(self.product, self.warehouse.lot_stock_id, 2)
        order = self._confirm_order(self.distribution)
        pick = order.picking_ids
        self.assertEqual(pick.move_ids.analytic_distribution, self.distribution)
        pick.action_assign()
        pick.button_validate()
        ship_move = pick.move_ids.move_dest_ids
        self.assertTrue(ship_move)
        self.assertEqual(ship_move.analytic_distribution, self.distribution)

    def test_delivery_without_analytic(self):
        """A sale line without distribution gives a delivery move without distribution."""
        order = self._confirm_order()
        self.assertFalse(order.picking_ids.move_ids.analytic_distribution)
