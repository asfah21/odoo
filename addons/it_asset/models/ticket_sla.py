from datetime import timedelta

from odoo import fields, models


class ITTicketSLA(models.Model):
    _name = 'it_asset.ticket.sla'
    _description = 'IT Ticket SLA Policy'
    _order = 'sequence, name'

    name = fields.Char(string='SLA Policy', required=True)
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], string='Priority', required=True)
    category_id = fields.Many2one(
        'it_asset.ticket.category',
        string='Ticket Category',
        ondelete='cascade',
        help='Leave empty to apply this policy to every category.',
    )
    sequence = fields.Integer(string='Sequence', default=10)
    response_hours = fields.Float(
        string='Response Time (hours)',
        required=True,
        default=4.0,
        help='Working hours allowed before the first response.',
    )
    resolution_hours = fields.Float(
        string='Resolution Time (hours)',
        required=True,
        default=24.0,
        help='Working hours allowed to resolve the ticket.',
    )
    warning_hours = fields.Float(
        string='Warning Threshold (hours)',
        default=1.0,
        help='Show a warning when this many hours are left before the deadline.',
    )
    calendar_id = fields.Many2one(
        'resource.calendar',
        string='Working Hours',
        help='Calendar used to compute SLA deadlines. Leave empty to use the company calendar.',
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
    )
    active = fields.Boolean(string='Active', default=True)

    def _get_calendar(self):
        self.ensure_one()
        company = self.company_id or self.env.company
        return self.calendar_id or company.resource_calendar_id

    def _add_working_hours(self, start_dt, hours):
        """Return ``start_dt`` plus ``hours`` of working time.

        When no calendar is configured, fall back to plain wall-clock hours so
        the SLA policy still works on installations without a working schedule.
        """
        self.ensure_one()
        start_dt = fields.Datetime.to_datetime(start_dt) or fields.Datetime.now()
        hours = hours or 0.0
        calendar = self._get_calendar()
        if calendar and hours:
            deadline = calendar.plan_hours(hours, start_dt, compute_leaves=True)
            if deadline:
                return deadline
        return start_dt + timedelta(hours=hours)

    def _count_working_hours(self, start_dt, end_dt):
        """Count working hours between two datetimes for SLA pause handling."""
        self.ensure_one()
        start_dt = fields.Datetime.to_datetime(start_dt)
        end_dt = fields.Datetime.to_datetime(end_dt)
        if not start_dt or not end_dt:
            return 0.0
        calendar = self._get_calendar()
        if calendar:
            return max(0.0, calendar.get_work_hours_count(start_dt, end_dt, compute_leaves=True))
        return max(0.0, (end_dt - start_dt).total_seconds() / 3600.0)
