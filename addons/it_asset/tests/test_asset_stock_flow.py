from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, new_test_user


class TestAssetSerialStockFlow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.officer = new_test_user(
            cls.env,
            login='it_asset_stock_officer',
            name='IT Asset Stock Officer',
            groups=(
                'base.group_user,it_asset.group_it_asset_user,'
                'it_asset.group_it_asset_officer'
            ),
        )
        cls.employee = cls.env['hr.employee'].create({
            'name': 'IT Asset Serial Employee',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Test Serial Radio',
            'type': 'consu',
            'is_storable': True,
            'tracking': 'serial',
        })
        cls.lot = cls.env['stock.lot'].create({
            'name': 'SN-TEST-RADIO-001',
            'product_id': cls.product.id,
            'company_id': cls.env.company.id,
        })
        asset_model = cls.env['it_asset.asset']
        cls.it_location = asset_model._get_it_location('it_source')
        cls.user_location = asset_model._get_it_location('it_user')
        cls.env['stock.quant']._update_available_quantity(
            cls.product, cls.it_location, 1.0, lot_id=cls.lot,
        )
        cls.category = cls.env['it_asset.category'].create({
            'name': 'Test Radio Category',
        })
        cls.asset = cls.env['it_asset.asset'].create({
            'name': 'Test Serial Radio Asset',
            'asset_tag': 'TEST-RADIO-001',
            'product_id': cls.product.id,
            'lot_id': cls.lot.id,
            'category_id': cls.category.id,
            'employee_id': cls.employee.id,
        })

    def _lot_quantity(self, location):
        quants = self.env['stock.quant'].search([
            ('product_id', '=', self.product.id),
            ('lot_id', '=', self.lot.id),
            ('location_id', '=', location.id),
        ])
        return sum(quants.mapped('quantity'))

    def _create_return(self, asset):
        return_doc = self.env['it_asset.asset_return'].with_user(
            self.officer
        ).create({
            'sender_id': self.employee.id,
            'receiver_id': self.employee.id,
            'return_date': fields.Date.context_today(self.env.user),
        })
        return_doc._add_asset_line(asset, {})
        return return_doc

    def test_serial_assignment_uses_asset_lot(self):
        self.assertEqual(self._lot_quantity(self.user_location), 1.0)
        self.assertEqual(self._lot_quantity(self.it_location), 0.0)
        self.assertEqual(self.asset.employee_id, self.employee)
        self.assertTrue(self.asset.is_stock_synced)

    def test_serial_return_moves_exact_lot_back_to_it(self):
        return_doc = self._create_return(self.asset)
        return_doc.action_confirm()

        self.assertEqual(return_doc.state, 'returned')
        self.assertEqual(self._lot_quantity(self.user_location), 0.0)
        self.assertEqual(self._lot_quantity(self.it_location), 1.0)
        self.assertFalse(self.asset.employee_id)
        self.assertFalse(self.asset.is_stock_synced)

    def test_serial_return_heals_stale_sync_flag(self):
        self.asset.sudo().with_context(skip_stock_move=True).write({
            'is_stock_synced': False,
        })
        return_doc = self._create_return(self.asset)
        return_doc.action_confirm()

        self.assertEqual(return_doc.state, 'returned')
        self.assertEqual(self._lot_quantity(self.user_location), 0.0)
        self.assertEqual(self._lot_quantity(self.it_location), 1.0)

    def test_serial_return_rejects_duplicate_quant_with_friendly_error(self):
        # Simulate inconsistent stock: the same serial is also still in IT
        # while the asset is assigned to the employee (User location).
        self.env['stock.quant']._update_available_quantity(
            self.product, self.it_location, 1.0, lot_id=self.lot,
        )
        return_doc = self._create_return(self.asset)
        with self.assertRaisesRegex(UserError, 'tidak konsisten'):
            with self.env.cr.savepoint():
                return_doc.action_confirm()

        self.assertEqual(return_doc.state, 'draft')
        self.assertEqual(self.asset.employee_id, self.employee)
        self.assertEqual(self._lot_quantity(self.user_location), 1.0)

    def test_serial_return_succeeds_when_stock_already_in_it(self):
        # Legacy state: owner and sync flag are set, but the physical quant
        # never left the IT location.
        self.env['stock.quant']._update_available_quantity(
            self.product, self.user_location, -1.0, lot_id=self.lot,
        )
        self.env['stock.quant']._update_available_quantity(
            self.product, self.it_location, 1.0, lot_id=self.lot,
        )
        self.assertTrue(self.asset.is_stock_synced)

        return_doc = self._create_return(self.asset)
        return_doc.action_confirm()

        self.assertEqual(return_doc.state, 'returned')
        self.assertEqual(self._lot_quantity(self.user_location), 0.0)
        self.assertEqual(self._lot_quantity(self.it_location), 1.0)
        self.assertFalse(self.asset.employee_id)
        self.assertFalse(self.asset.is_stock_synced)

    def test_serial_return_reports_stock_in_other_location(self):
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1,
        )
        self.env['stock.quant']._update_available_quantity(
            self.product, self.user_location, -1.0, lot_id=self.lot,
        )
        self.env['stock.quant']._update_available_quantity(
            self.product, warehouse.lot_stock_id, 1.0, lot_id=self.lot,
        )

        return_doc = self._create_return(self.asset)
        with self.assertRaisesRegex(UserError, 'Lokasi stok saat ini'):
            with self.env.cr.savepoint():
                return_doc.action_confirm()

        self.assertEqual(return_doc.state, 'draft')
        self.assertEqual(
            self._lot_quantity(warehouse.lot_stock_id), 1.0,
        )

    def test_handover_reconciles_legacy_owner_with_stock_in_it(self):
        self.env['stock.quant']._update_available_quantity(
            self.product, self.user_location, -1.0, lot_id=self.lot,
        )
        self.env['stock.quant']._update_available_quantity(
            self.product, self.it_location, 1.0, lot_id=self.lot,
        )
        new_employee = self.env['hr.employee'].create({
            'name': 'IT Asset Serial Employee 2',
        })
        handover = self.env['it_asset.handover'].with_user(
            self.officer
        ).create({
            'asset_id': self.asset.id,
            'sender_id': self.employee.id,
            'receiver_id': new_employee.id,
            'handover_date': fields.Date.context_today(self.env.user),
        })
        handover.action_sign()

        self.assertEqual(handover.state, 'signed')
        self.assertEqual(self.asset.employee_id, new_employee)
        self.assertTrue(self.asset.is_stock_synced)
        self.assertEqual(self._lot_quantity(self.user_location), 1.0)
        self.assertEqual(self._lot_quantity(self.it_location), 0.0)
