from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, new_test_user


class TestITAssetSecurity(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env['it_asset.category'].search(
            [('name', '=', 'Laptop')], limit=1
        ) or cls.env['it_asset.category'].create({'name': 'Laptop'})
        cls.printer_category = cls.env['it_asset.category'].search(
            [('name', '=', 'Printer')], limit=1
        ) or cls.env['it_asset.category'].create({'name': 'Printer'})
        cls.product = cls.env['product.product'].create({
            'name': 'Test Service Item',
            'type': 'service',
        })
        cls.user = new_test_user(
            cls.env,
            login='it_asset_regular_user',
            name='IT Asset Regular User',
            groups='base.group_user,it_asset.group_it_asset_user',
        )
        cls.officer = new_test_user(
            cls.env,
            login='it_asset_officer_user',
            name='IT Asset Officer',
            groups=(
                'base.group_user,it_asset.group_it_asset_user,'
                'it_asset.group_it_asset_officer'
            ),
        )
        cls.employee = cls.env['hr.employee'].create({
            'name': 'IT Asset Regular Employee',
            'user_id': cls.user.id,
        })
        cls.asset = cls.env['it_asset.asset'].create({
            'name': 'Test Laptop',
            'asset_tag': 'TEST-LAPTOP-1',
            'product_id': cls.product.id,
            'category_id': cls.category.id,
        })
        cls.printer = cls.env['it_asset.asset'].create({
            'name': 'Test Printer',
            'asset_tag': 'TEST-PRINTER-1',
            'product_id': cls.product.id,
            'category_id': cls.printer_category.id,
        })

    def test_regular_user_can_read_but_not_write_assets(self):
        self.assertEqual(
            self.asset.with_user(self.user).name,
            'Test Laptop',
        )
        with self.assertRaises(AccessError):
            self.asset.with_user(self.user).write({'name': 'Changed'})

    def test_request_approval_requires_officer(self):
        request = self.env['it_asset.request'].with_user(self.user).create({
            'employee_id': self.employee.id,
            'category_id': self.category.id,
        })
        self.assertEqual(request.state, 'draft')

        request.with_user(self.user).action_submit()
        self.assertEqual(request.state, 'submitted')

        with self.assertRaises(AccessError):
            request.with_user(self.user).action_approve()

        request.with_user(self.officer).action_approve()
        self.assertEqual(request.state, 'approved')

    def test_user_cannot_create_or_force_approved_request(self):
        with self.assertRaises(AccessError):
            self.env['it_asset.request'].with_user(self.user).create({
                'employee_id': self.employee.id,
                'category_id': self.category.id,
                'state': 'approved',
            })

        request = self.env['it_asset.request'].with_user(self.user).create({
            'employee_id': self.employee.id,
            'category_id': self.category.id,
        })
        with self.assertRaises(AccessError):
            request.with_user(self.user).write({'state': 'approved'})

    def test_user_cannot_force_damage_report_status(self):
        report = self.env['it_asset.damage_report'].with_user(self.user).create({
            'asset_id': self.asset.id,
            'damage_type': 'physical',
            'description': 'Screen cracked',
        })
        with self.assertRaises(UserError):
            report.with_user(self.user).write({'state': 'confirmed'})

    def test_user_cannot_set_fulfilled_quantity(self):
        request = self.env['it_asset.material_request'].create({
            'employee_id': self.employee.id,
            'line_ids': [(0, 0, {
                'name': 'Network Cable',
                'quantity': 2,
            })],
        })
        line = request.line_ids
        with self.assertRaises(AccessError):
            line.with_user(self.user).write({'qty_fulfilled': 1})

    def test_handover_status_cannot_be_forced(self):
        handover = self.env['it_asset.item.handover'].create({
            'sender_id': self.employee.id,
            'receiver_id': self.employee.id,
        })
        with self.assertRaises(UserError):
            handover.with_user(self.officer).write({'state': 'signed'})

    def test_requester_cannot_resolve_ticket(self):
        ticket = self.env['it_asset.ticket'].with_user(self.user).create({
            'subject': 'Cannot access shared folder',
            'category_id': self.env.ref('it_asset.ticket_cat_hardware').id,
        })
        with self.assertRaises(AccessError):
            ticket.with_user(self.user).action_resolve()

    def test_regular_user_cannot_create_item_handover(self):
        with self.assertRaises(AccessError):
            self.env['it_asset.item.handover'].with_user(self.user).create({
                'sender_id': self.employee.id,
                'receiver_id': self.employee.id,
            })

    def test_printer_diff_uses_previous_same_date_reading(self):
        today = fields.Date.context_today(self.env.user)
        first = self.env['it_asset.printer.usage'].create({
            'asset_id': self.printer.id,
            'date': today,
            'color_pages': 10,
            'bw_pages': 90,
        })
        second = self.env['it_asset.printer.usage'].create({
            'asset_id': self.printer.id,
            'date': today,
            'color_pages': 20,
            'bw_pages': 130,
        })

        self.assertEqual(first.pages_diff, 0)
        self.assertEqual(second.total_pages, 150)
        self.assertEqual(second.pages_diff, 50)
        self.assertEqual(second.bw_diff, 40)
        self.assertEqual(second.color_diff, 10)

    def test_name_search_keeps_caller_domain(self):
        other = self.env['it_asset.asset'].create({
            'name': 'Laptop Other',
            'asset_tag': 'TEST-LAPTOP-2',
            'product_id': self.product.id,
            'category_id': self.category.id,
        })
        results = self.env['it_asset.asset'].name_search(
            'Laptop',
            args=[('id', '=', self.asset.id)],
        )
        self.assertEqual([result[0] for result in results], [self.asset.id])
        self.assertNotIn(other.id, [result[0] for result in results])
