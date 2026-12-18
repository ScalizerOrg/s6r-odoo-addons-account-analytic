# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMrpStockAnalyticChildMo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Dedicated company: the flows do not depend on the configuration of the database
        company = cls.env["res.company"].create({"name": "Child MO"})
        cls.env.user.company_ids |= company
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[company.id]))
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse.manu_type_id.auto_confirm_production = True
        route_mto = cls.warehouse.mto_pull_id.route_id
        route_mto.active = True
        cls._set_mto_rules()
        routes = route_mto | cls.warehouse.manufacture_pull_id.route_id
        plan = cls.env["account.analytic.plan"].create({"name": "Sub-assembly"})
        cls.account_1 = cls.env["account.analytic.account"].create({"name": "Account 1", "plan_id": plan.id})
        cls.account_2 = cls.env["account.analytic.account"].create({"name": "Account 2", "plan_id": plan.id})
        cls.distribution_1 = {str(cls.account_1.id): 100.0}
        cls.distribution_2 = {str(cls.account_2.id): 100.0}
        # Machine <- Sub-assembly (MTO) <- Sub-sub-assembly (MTO) <- Part (in stock)
        cls.part = cls._create_product("Part", "PART")
        cls.sub_sub = cls._create_product("Sub-sub-assembly", "SUB-SUB", routes)
        cls.sub = cls._create_product("Sub-assembly", "SUB", routes)
        cls.machine = cls._create_product("Machine", "MACHINE")
        for product, component in ((cls.machine, cls.sub), (cls.sub, cls.sub_sub), (cls.sub_sub, cls.part)):
            cls.env["mrp.bom"].create(
                {
                    "product_tmpl_id": product.product_tmpl_id.id,
                    "bom_line_ids": [Command.create({"product_id": component.id, "product_qty": 1})],
                }
            )
        cls.env["stock.quant"]._update_available_quantity(cls.part, cls.warehouse.lot_stock_id, 10)

    @classmethod
    def _create_product(cls, name, default_code, routes=None):
        return cls.env["product.product"].create(
            {
                "name": name,
                "default_code": default_code,
                "is_storable": True,
                "route_ids": [Command.set(routes.ids if routes else [])],
            }
        )

    @classmethod
    def _set_mto_rules(cls):
        """Make the replenish on order rules of the warehouse procure on order."""
        rules = cls.warehouse.mto_pull_id.route_id.rule_ids.filtered(lambda rule: rule.warehouse_id == cls.warehouse)
        rules.procure_method = "make_to_order"

    def _confirm_production(self, distribution=False):
        production = self.env["mrp.production"].create(
            {
                "product_id": self.machine.id,
                "product_qty": 1,
                "picking_type_id": self.warehouse.manu_type_id.id,
                "analytic_distribution": distribution,
            }
        )
        production.action_confirm()
        return production

    def _get_children(self, production):
        """Return the child and the grandchild orders of the production."""
        child = production._get_children()
        grandchild = child._get_children()
        self.assertEqual(child.product_id, self.sub)
        self.assertEqual(grandchild.product_id, self.sub_sub)
        return child, grandchild

    def _assert_distribution(self, productions, distribution):
        for production in productions:
            self.assertEqual(production.analytic_distribution, distribution)
            self.assertEqual(production.move_raw_ids.analytic_distribution, distribution)

    def test_child_orders_created_with_distribution(self):
        production = self._confirm_production(self.distribution_1)
        self._assert_distribution(self._get_children(production), self.distribution_1)

    def test_child_orders_created_without_distribution(self):
        production = self._confirm_production()
        for child in self._get_children(production):
            self.assertFalse(child.analytic_distribution)

    def test_distribution_changed_not_carried_to_children(self):
        production = self._confirm_production(self.distribution_1)
        children = self._get_children(production)
        self._assert_distribution(children, self.distribution_1)
        production.analytic_distribution = self.distribution_2
        self._assert_distribution(children, self.distribution_1)

    def test_distribution_set_after_confirmation_not_carried_to_children(self):
        production = self._confirm_production()
        production.analytic_distribution = self.distribution_1
        for child in self._get_children(production):
            self.assertFalse(child.analytic_distribution)

    def test_two_steps_manufacturing(self):
        self.warehouse.manufacture_steps = "pbm"
        self._set_mto_rules()
        production = self._confirm_production(self.distribution_1)
        self._assert_distribution(self._get_children(production), self.distribution_1)
