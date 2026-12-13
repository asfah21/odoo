from odoo.tests.common import TransactionCase


class TestPublicTicketPortal(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env['it_asset.ticket.category'].search(
            [('code', '=', 'other')], limit=1
        )
        if not cls.category:
            cls.category = cls.env['it_asset.ticket.category'].create({
                'name': 'Other',
                'code': 'other',
                'public_visible': True,
            })
        cls.category.public_visible = True
        cls.env['ir.config_parameter'].sudo().set_param(
            'it_asset_ticketing_portal.frontend_url',
            'https://support.example.com',
        )
        cls.ticket = cls.env['it_asset.ticket'].with_context(
            skip_ticket_reporter_default=True
        ).create({
            'subject': 'Laptop tidak bisa connect WiFi',
            'description': '<p>Laptop tidak bisa connect WiFi.</p>',
            'category_id': cls.category.id,
            'channel': 'public_web',
            'reported_by_id': False,
            'reporter_name': 'Budi',
            'reporter_contact': 'budi@example.com',
            'contact_type': 'email',
            'is_public_submission': True,
            'public_ip': '127.0.0.1',
        })

    def test_public_ticket_has_token_and_tracking_url(self):
        self.assertTrue(self.ticket.public_token)
        self.assertGreaterEqual(len(self.ticket.public_token), 20)
        self.assertIn('/t/', self.ticket.public_tracking_url)

    def test_public_payload_only_exposes_safe_fields(self):
        payload = self.ticket.get_public_payload()
        self.assertEqual(payload['ticket_code'], self.ticket.name)
        self.assertEqual(payload['subject'], 'Laptop tidak bisa connect WiFi')
        self.assertIn('status', payload)
        self.assertIn('timeline', payload)
        self.assertNotIn('assigned_to_id', payload)
        self.assertNotIn('reporter_contact', payload)
        self.assertNotIn('public_ip', payload)
        self.assertNotIn('partner_id', payload)

    def test_public_tracking_url_uses_frontend_parameter(self):
        self.assertEqual(
            self.ticket.public_tracking_url,
            f'https://support.example.com/t/{self.ticket.public_token}',
        )

    def test_public_tracking_url_moves_legacy_frontend_to_home(self):
        self.env['ir.config_parameter'].sudo().set_param(
            'it_asset_ticketing_portal.frontend_url',
            'https://support.example.com/ui/ticket/',
        )
        self.ticket._compute_public_tracking_url()
        self.assertEqual(
            self.ticket.public_tracking_url,
            f'https://support.example.com/ui/home/ticket/t/{self.ticket.public_token}',
        )

    def test_public_category_visibility(self):
        self.assertTrue(self.category.public_visible)
