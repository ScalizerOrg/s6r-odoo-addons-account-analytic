# Copyright 2026 Scalizer (<https://www.scalizer.fr>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from collections import defaultdict

from odoo import Command, fields, models
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = "stock.move"

    def _action_done(self, cancel_backorder=False):
        """Create the journal entries of the components leaving the valuation."""
        moves = super()._action_done(cancel_backorder=cancel_backorder)
        moves._create_component_account_move()
        return moves

    def _is_component_account_move_needed(self):
        """Tell whether the move needs a journal entry taking its product out of the stock.

        This is the case of a valued move to a location excluded from the
        valuation (e.g. Stock -> Pre-Production), or of its return, for a
        storable product with a value and not supplied on order (MTO).

        :return: True if a journal entry must be created for the move
        :rtype: bool
        """
        self.ensure_one()
        if self.state != "done" or not self.product_id.is_storable or self.account_move_id:
            return False
        if not (
            (self.is_out and self.location_dest_id.exclude_from_valuation)
            or (self.is_in and self.location_id.exclude_from_valuation)
        ):
            return False
        if (self.origin_returned_move_id or self).procure_method == "make_to_order":
            return False
        return not self.company_currency_id.is_zero(self.value)

    def _get_component_production(self):
        """Return the manufacturing order fed by the move, or by the move it returns.

        :return: the manufacturing order, empty if none or several
        :rtype: mrp.production
        """
        self.ensure_one()
        origin = self.origin_returned_move_id or self
        # A return unlinks the original move from the component move: fall back on its production group
        production = origin.move_dest_ids.raw_material_production_id or origin.production_group_id.production_ids
        return production if len(production) == 1 else self.env["mrp.production"]

    def _get_component_account_journal(self):
        """Return the journal of the component journal entry.

        :return: the journal of the product category, else the inventory valuation journal of the company
        :rtype: account.journal
        :raise UserError: if no journal is defined
        """
        self.ensure_one()
        product = self.product_id.with_company(self.company_id)
        journal = product.categ_id.property_stock_journal or self.company_id.account_stock_journal_id
        if not journal:
            raise UserError(
                self.env._(
                    "Please set the Journal for Inventory Valuation in the settings, or a Stock Journal on the "
                    "product category %(category)s.",
                    category=product.categ_id.display_name,
                )
            )
        return journal

    def _get_component_account_move_line_vals(self):
        """Return the journal items taking the product of the move out of the stock.

        The stock variation account is debited with the analytic distribution
        of the move (the one of its manufacturing order), the stock valuation
        account is credited.
        The value of a return is positive, which reverses both lines.

        :return: the values of the journal items
        :rtype: list
        :raise UserError: if the stock valuation or variation account is missing
        """
        self.ensure_one()
        product = self.product_id.with_company(self.company_id)
        accounts = product._get_product_accounts()
        if not accounts["stock_valuation"] or not accounts["stock_variation"]:
            raise UserError(
                self.env._(
                    "Please set a Stock Valuation Account and its Stock Variation Account on the product category "
                    "%(category)s to validate the move of %(product)s.",
                    category=product.categ_id.display_name,
                    product=product.display_name,
                )
            )
        common_vals = {
            "name": f"{self.reference} - {product.name}",
            "product_id": product.id,
            "stock_move_id": self.id,
            "quantity": self._get_valued_qty(),
            "product_uom_id": product.uom_id.id,
        }
        distribution = (
            self._get_component_production().analytic_distribution
            or (self.origin_returned_move_id or self)._get_analytic_distribution()
        )
        return [
            {
                **common_vals,
                "account_id": accounts["stock_variation"].id,
                "balance": -self.value,
                "analytic_distribution": distribution or False,
            },
            {
                **common_vals,
                "account_id": accounts["stock_valuation"].id,
                "balance": self.value,
            },
        ]

    def _get_component_account_move_ref(self):
        """Return the reference of the component journal entry: picking / manufacturing order / project.

        :return: the reference
        :rtype: str
        """
        production = self.mapped(lambda move: move._get_component_production())
        names = [
            self.picking_id.name or ", ".join(dict.fromkeys(self.mapped("reference"))),
            ", ".join(production.mapped("name")),
            ", ".join(production.project_id.mapped("name")),
        ]
        return " / ".join(name for name in names if name)

    def _create_component_account_move(self):
        """Create and post one journal entry per picking taking its components out of the stock.

        The entry is created as superuser: the stock user validating the picking
        needs no accounting rights.

        :return: the journal entries
        :rtype: account.move
        """
        moves_by_key = defaultdict(lambda: self.env["stock.move"])
        for move in self.sudo():
            if move._is_component_account_move_needed():
                key = (move.company_id, move.picking_id, move._get_component_account_journal())
                moves_by_key[key] |= move

        account_moves = self.env["account.move"].sudo()
        for (company, _picking, journal), moves in moves_by_key.items():
            account_move = (
                self.env["account.move"]
                .sudo()
                .with_company(company)
                .create(
                    {
                        "move_type": "entry",
                        "journal_id": journal.id,
                        "company_id": company.id,
                        "date": self.env.context.get("force_period_date") or fields.Date.context_today(self),
                        "ref": moves._get_component_account_move_ref(),
                        "line_ids": [
                            Command.create(vals) for move in moves for vals in move._get_component_account_move_line_vals()
                        ],
                    }
                )
            )
            moves.account_move_id = account_move
            account_move._post()
            account_moves |= account_move
        return account_moves
