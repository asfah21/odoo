from odoo import fields, models


class ITTicketCategory(models.Model):
    _name = 'it_asset.ticket.category'
    _description = 'IT Ticket Category'
    _order = 'sequence, name'

    name = fields.Char(string='Category', required=True, translate=True)
    code = fields.Char(string='Code', required=True)
    description = fields.Text(string='Description')
    default_ticket_type = fields.Selection([
        ('incident', 'Incident'),
        ('service_request', 'Service Request'),
        ('change_request', 'Change Request'),
        ('question', 'Question'),
    ], string='Default Ticket Type', default='incident')
    default_assignee_id = fields.Many2one(
        'hr.employee',
        string='Default Assignee',
        help='If set, new tickets in this category are automatically assigned to this employee.',
    )
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)

    _sql_constraints = [
        ('unique_code', 'unique(code)', 'Ticket category code must be unique!'),
    ]
