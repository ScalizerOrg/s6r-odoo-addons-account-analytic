# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestMrpComponentPickingAccountMove(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.warehouse.manufacture_steps = "pbm"
        cls.warehouse.pbm_type_id.analytic_costs = False
        cls.pre_production = cls.warehouse.pbm_loc_id
        cls.pre_production.exclude_from_valuation = True
        cls.stock = cls.warehouse.lot_stock_id

        cls.variation_account = cls.env["account.account"].create(
            {"name": "Stock Variation", "code": "603310", "account_type": "expense"}
        )
        cls.valuation_account = cls.env["account.account"].create(
            {
                "name": "Stock Valuation",
                "code": "310010",
                "account_type": "asset_current",
                "account_stock_variation_id": cls.variation_account.id,
            }
        )
        cls.journal = cls.env["account.journal"].create({"name": "Inventory", "code": "TINV", "type": "general"})
        cls.company.account_stock_journal_id = cls.journal
        cls.category = cls.env["product.category"].create(
            {
                "name": "Components",
                "property_cost_method": "average",
                "property_stock_valuation_account_id": cls.valuation_account.id,
            }
        )

        plan = cls.env["account.analytic.plan"].create({"name": "Plan"})
        cls.analytic_account = cls.env["account.analytic.account"].create({"name": "Affaire", "plan_id": plan.id})
        cls.project = cls.env["project.project"].create({"name": "Affaire", "account_id": cls.analytic_account.id})

        cls.component = cls._create_component("Component", 10)
        cls.component_mto = cls._create_component("Component MTO", 30)
        cls.finished = cls.env["product.product"].create({"name": "Finished", "is_storable": True})
        cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.finished.product_tmpl_id.id,
                "bom_line_ids": [
                    (0, 0, {"product_id": cls.component.id, "product_qty": 2}),
                    (0, 0, {"product_id": cls.component_mto.id, "product_qty": 1}),
                ],
            }
        )

    @classmethod
    def _create_component(cls, name, cost, category=None):
        product = cls.env["product.product"].create(
            {
                "name": name,
                "is_storable": True,
                "categ_id": (category or cls.category).id,
                "standard_price": cost,
            }
        )
        cls.env["stock.quant"]._update_available_quantity(product, cls.stock, 10)
        return product

    def _get_component_picking(self, quantity=1):
        production = self.env["mrp.production"].create(
            {"product_id": self.finished.id, "product_qty": quantity, "project_id": self.project.id}
        )
        production.action_confirm()
        picking = production.picking_ids.filtered(lambda p: p.picking_type_id == self.warehouse.pbm_type_id)
        picking.action_assign()
        return production, picking

    def _validate(self, picking):
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")

    def _get_line(self, account_move, account):
        return account_move.line_ids.filtered(lambda line: line.account_id == account)

    def test_picking_mts(self):
        production, picking = self._get_component_picking()
        self._validate(picking)
        account_move = picking.account_move_ids
        self.assertEqual(len(account_move), 1)
        self.assertEqual(account_move.state, "posted")
        self.assertEqual(account_move.journal_id, self.journal)
        self.assertIn(picking.name, account_move.ref)
        self.assertIn(production.name, account_move.ref)
        self.assertIn(self.project.name, account_move.ref)
        debit = self._get_line(account_move, self.variation_account)
        credit = self._get_line(account_move, self.valuation_account)
        # 2 x 10 + 1 x 30
        self.assertAlmostEqual(sum(debit.mapped("debit")), 50)
        self.assertAlmostEqual(sum(credit.mapped("credit")), 50)
        self.assertEqual(debit.mapped("analytic_distribution"), [{str(self.analytic_account.id): 100}] * 2)
        self.assertFalse(any(credit.mapped("analytic_distribution")))
        self.assertAlmostEqual(sum(debit.analytic_line_ids.mapped("amount")), -50)

    def test_picking_mts_mto(self):
        _production, picking = self._get_component_picking()
        picking.move_ids.filtered(lambda m: m.product_id == self.component_mto).procure_method = "make_to_order"
        self._validate(picking)
        lines = self._get_line(picking.account_move_ids, self.variation_account)
        self.assertEqual(lines.product_id, self.component)
        self.assertAlmostEqual(lines.debit, 20)

    def test_picking_mto_only(self):
        _production, picking = self._get_component_picking()
        picking.move_ids.procure_method = "make_to_order"
        self._validate(picking)
        self.assertFalse(picking.account_move_ids)

    def test_picking_no_cost(self):
        self.component.standard_price = 0
        _production, picking = self._get_component_picking()
        self._validate(picking)
        self.assertEqual(self._get_line(picking.account_move_ids, self.variation_account).product_id, self.component_mto)

    def test_backorder(self):
        _production, picking = self._get_component_picking(quantity=2)
        picking.move_ids.filtered(lambda m: m.product_id == self.component).quantity = 1
        picking.move_ids.picked = True
        picking.with_context(cancel_backorder=False)._action_done()
        backorder = picking.backorder_ids
        self.assertTrue(backorder)
        self.assertAlmostEqual(sum(picking.account_move_ids.line_ids.mapped("debit")), 70)
        self._validate(backorder)
        self.assertEqual(len(backorder.account_move_ids), 1)
        self.assertNotEqual(backorder.account_move_ids, picking.account_move_ids)
        self.assertAlmostEqual(sum(backorder.account_move_ids.line_ids.mapped("debit")), 30)

    def test_return(self):
        production, picking = self._get_component_picking()
        self._validate(picking)
        self.component.standard_price = 99
        return_picking = picking._create_return()
        return_picking.move_ids.filtered(lambda m: m.product_id == self.component).quantity = 2
        return_picking.move_ids.filtered(lambda m: m.product_id == self.component_mto).unlink()
        return_picking.action_confirm()
        self._validate(return_picking)
        account_move = return_picking.account_move_ids
        self.assertEqual(len(account_move), 1)
        self.assertIn(production.name, account_move.ref)
        credit = self._get_line(account_move, self.variation_account)
        self.assertAlmostEqual(credit.credit, 20)
        self.assertEqual(credit.analytic_distribution, {str(self.analytic_account.id): 100})
        self.assertAlmostEqual(self._get_line(account_move, self.valuation_account).debit, 20)

    def test_missing_variation_account(self):
        valuation_account = self.env["account.account"].create(
            {"name": "Stock Valuation 2", "code": "310020", "account_type": "asset_current"}
        )
        category = self.env["product.category"].create(
            {"name": "No variation", "property_stock_valuation_account_id": valuation_account.id}
        )
        self.component.categ_id = category
        _production, picking = self._get_component_picking()
        picking.move_ids.picked = True
        with self.assertRaises(UserError):
            picking.button_validate()

    def test_category_journal(self):
        journal = self.env["account.journal"].create({"name": "Category", "code": "TCAT", "type": "general"})
        self.category.property_stock_journal = journal
        _production, picking = self._get_component_picking()
        self._validate(picking)
        self.assertEqual(picking.account_move_ids.journal_id, journal)

    def test_stock_user(self):
        user = new_test_user(self.env, login="stock_user", groups="stock.group_stock_user,mrp.group_mrp_user")
        _production, picking = self._get_component_picking()
        self._validate(picking.with_user(user))
        self.assertEqual(picking.account_move_ids.state, "posted")

    def test_pre_production_not_valued(self):
        _production, picking = self._get_component_picking()
        self._validate(picking)
        self.assertFalse(self.pre_production.is_valued)
        self.assertNotIn(self.pre_production, self.env["stock.location"].search([("is_valued", "=", True)]))
        self.assertAlmostEqual(self.component.total_value, 80)
