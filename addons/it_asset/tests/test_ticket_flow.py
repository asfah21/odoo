from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, new_test_user


class TestITTicketFlow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env.ref('it_asset.ticket_cat_hardware')
        cls.user_a = new_test_user(
            cls.env, login='ticket_user_a', name='Ticket User A',
            groups='base.group_user,it_asset.group_it_ticket_user',
        )
        cls.user_b = new_test_user(
            cls.env, login='ticket_user_b', name='Ticket User B',
            groups='base.group_user,it_asset.group_it_ticket_user',
        )
        cls.manager_user = new_test_user(
            cls.env, login='ticket_manager', name='Ticket Manager',
            groups='base.group_user,it_asset.group_it_ticket_manager',
        )
        cls.employee_a = cls.env['hr.employee'].create({
            'name': 'Ticket Employee A',
            'user_id': cls.user_a.id,
        })
        cls.employee_b = cls.env['hr.employee'].create({
            'name': 'Ticket Employee B',
            'user_id': cls.user_b.id,
        })
        cls.agent = cls.env['hr.employee'].create({'name': 'IT Agent'})

    def _create_ticket(self, **vals):
        values = {
            'subject': 'Laptop cannot boot',
            'category_id': self.category.id,
            'reported_by_id': self.employee_a.id,
            'priority': 'high',
        }
        values.update(vals)
        return self.env['it_asset.ticket'].create(values)

    def test_ticket_sequence_and_sla(self):
        ticket = self._create_ticket()

        self.assertIn('/TKT/GSI-IT/', ticket.name)
        self.assertTrue(ticket.sla_id)
        self.assertEqual(ticket.sla_id.priority, 'high')
        self.assertTrue(ticket.response_deadline)
        self.assertTrue(ticket.resolution_deadline)
        self.assertLessEqual(ticket.response_deadline, ticket.resolution_deadline)

    def test_ticket_workflow(self):
        ticket = self._create_ticket(assigned_to_id=self.agent.id)

        self.assertEqual(ticket.state, 'assigned')
        self.assertTrue(ticket.assigned_date)

        ticket.action_start()
        self.assertEqual(ticket.state, 'in_progress')
        self.assertTrue(ticket.first_response_date)

        ticket.action_set_pending()
        self.assertEqual(ticket.state, 'pending')
        self.assertTrue(ticket.sla_paused_at)

        ticket.action_resume()
        self.assertEqual(ticket.state, 'in_progress')
        self.assertFalse(ticket.sla_paused_at)

        ticket.action_set_pending()
        self.assertEqual(ticket.state, 'pending')

        with self.assertRaises(UserError):
            ticket.action_resolve()

        ticket.resolution = '<p>Replaced the RAM module.</p>'
        ticket.action_resolve()
        self.assertEqual(ticket.state, 'resolved')
        self.assertTrue(ticket.resolved_date)
        self.assertFalse(ticket.sla_paused_at)

        ticket.action_reopen()
        self.assertEqual(ticket.state, 'in_progress')
        self.assertEqual(ticket.reopen_count, 1)
        self.assertFalse(ticket.resolved_date)
        self.assertFalse(ticket.closed_date)

    def test_requester_only_sees_own_ticket(self):
        ticket = self._create_ticket()

        ticket_as_a = self.env['it_asset.ticket'].with_user(self.user_a)
        ticket_as_b = self.env['it_asset.ticket'].with_user(self.user_b)

        self.assertEqual(ticket_as_a.search_count([('id', '=', ticket.id)]), 1)
        self.assertEqual(ticket_as_b.search_count([('id', '=', ticket.id)]), 0)

    def test_requester_can_create_ticket(self):
        ticket = self.env['it_asset.ticket'].with_user(self.user_a).create({
            'subject': 'Cannot access shared folder',
            'category_id': self.category.id,
        })

        self.assertEqual(ticket.reported_by_id, self.employee_a)
        self.assertEqual(ticket.state, 'new')
        self.assertIn('/TKT/GSI-IT/', ticket.name)
        self.assertTrue(ticket.sla_id)

    def test_agent_sees_all_tickets(self):
        ticket = self._create_ticket()
        agent_user = new_test_user(
            self.env, login='ticket_agent_visibility', name='Ticket Agent',
            groups='base.group_user,it_asset.group_it_ticket_agent',
        )

        ticket_as_agent = self.env['it_asset.ticket'].with_user(agent_user)
        self.assertEqual(ticket_as_agent.search_count([('id', '=', ticket.id)]), 1)

    def test_damage_report_requires_asset(self):
        ticket = self._create_ticket()

        with self.assertRaises(UserError):
            ticket.action_create_damage_report()

    def test_pending_resolution_sla_is_paused(self):
        ticket = self._create_ticket(assigned_to_id=self.agent.id)
        ticket.action_start()
        ticket.action_set_pending()
        ticket.sudo().with_context(skip_ticket_workflow=True).write({
            'resolution_deadline': fields.Datetime.now() - timedelta(hours=1),
        })

        self.assertEqual(ticket.sla_resolution_status, 'on_track')
        self.assertFalse(ticket.is_overdue)
        self.assertEqual(
            self.env['it_asset.ticket'].search_count([
                ('id', '=', ticket.id),
                ('is_overdue', '=', True),
            ]), 0,
        )

    def test_dashboard_ticket_stats(self):
        self._create_ticket()

        stats = self.env['it_asset.asset'].with_user(self.manager_user).get_dashboard_stats()

        self.assertIn('tickets_open', stats)
        self.assertIn('tickets_overdue', stats)
        self.assertIn('tickets_resolved_today', stats)
        self.assertIn('tickets_my_open', stats)
        self.assertGreaterEqual(stats['tickets_open'], 1)

    def test_overdue_search_and_dashboard(self):
        ticket = self._create_ticket(assigned_to_id=self.agent.id)
        self.assertFalse(ticket.is_overdue)

        ticket.sudo().with_context(skip_ticket_workflow=True).write({
            'response_deadline': fields.Datetime.now() - timedelta(hours=1),
        })
        self.assertTrue(ticket.is_overdue)
        self.assertEqual(
            self.env['it_asset.ticket'].search_count([
                ('id', '=', ticket.id),
                ('is_overdue', '=', True),
            ]), 1,
        )

        stats = self.env['it_asset.asset'].with_user(self.manager_user).get_dashboard_stats()
        self.assertGreaterEqual(stats['tickets_overdue'], 1)

