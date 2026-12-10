from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError
from odoo.osv import expression
from odoo.tools import html2plaintext


class ITAssetTicket(models.Model):
    _name = 'it_asset.ticket'
    _description = 'IT Helpdesk Ticket'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'
    _rec_name = 'name'

    # ------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------
    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
    )
    subject = fields.Char(string='Subject', required=True, tracking=True)
    description = fields.Html(string='Description')
    ticket_type = fields.Selection([
        ('incident', 'Incident'),
        ('service_request', 'Service Request'),
        ('change_request', 'Change Request'),
        ('question', 'Question'),
    ], string='Ticket Type', default='incident', required=True, tracking=True)
    category_id = fields.Many2one(
        'it_asset.ticket.category',
        string='Category',
        required=True,
        ondelete='restrict',
        tracking=True,
        default=lambda self: self._default_category(),
    )
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], string='Priority', default='medium', required=True, tracking=True)
    channel = fields.Selection([
        ('walk_in', 'Walk-in'),
        ('phone', 'Phone'),
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('portal', 'Portal'),
        ('monitoring', 'Monitoring'),
        ('other', 'Other'),
    ], string='Channel', default='walk_in', required=True)
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
    )

    # ------------------------------------------------------------
    # People
    # ------------------------------------------------------------
    reported_by_id = fields.Many2one(
        'hr.employee',
        string='Reported By',
        required=False,
        tracking=True,
        default=lambda self: self.env.user.employee_id,
        help='Optional for public/guest tickets submitted without an Odoo login.',
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        related='reported_by_id.department_id',
        store=True,
        readonly=True,
    )
    assigned_to_id = fields.Many2one(
        'hr.employee',
        string='Assigned To',
        tracking=True,
    )
    assigned_date = fields.Datetime(string='Assigned On', readonly=True, copy=False)
    resolved_by_id = fields.Many2one(
        'hr.employee',
        string='Resolved By',
        readonly=True,
        copy=False,
    )

    # ------------------------------------------------------------
    # Asset / location context
    # ------------------------------------------------------------
    asset_id = fields.Many2one(
        'it_asset.asset',
        string='Related Asset',
        domain="[('state', '!=', 'retired')]",
        tracking=True,
    )
    asset_tag = fields.Char(
        string='Asset Tag',
        related='asset_id.asset_tag',
        store=True,
        readonly=True,
    )
    unit_id = fields.Many2one('it_asset.unit', string='Related Unit')
    location_detail = fields.Char(string='Location / Room')

    # ------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------
    state = fields.Selection([
        ('new', 'New'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('pending', 'Pending'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='new', required=True, tracking=True, copy=False)
    pending_reason = fields.Selection([
        ('waiting_user', 'Waiting for User'),
        ('waiting_vendor', 'Waiting for Vendor'),
        ('waiting_sparepart', 'Waiting for Spare Part'),
        ('other', 'Other'),
    ], string='Pending Reason', copy=False)
    resolution = fields.Html(string='Resolution', copy=False)
    root_cause = fields.Selection([
        ('hardware', 'Hardware'),
        ('software', 'Software'),
        ('network', 'Network'),
        ('user_error', 'User Error'),
        ('other', 'Other'),
    ], string='Root Cause', copy=False)
    reopen_count = fields.Integer(string='Reopen Count', default=0, readonly=True, copy=False)

    # ------------------------------------------------------------
    # SLA
    # ------------------------------------------------------------
    sla_id = fields.Many2one('it_asset.ticket.sla', string='SLA Policy', readonly=True, copy=False)
    response_deadline = fields.Datetime(string='Response Deadline', readonly=True, copy=False)
    resolution_deadline = fields.Datetime(string='Resolution Deadline', readonly=True, copy=False)
    first_response_date = fields.Datetime(string='First Response', readonly=True, copy=False)
    resolved_date = fields.Datetime(string='Resolved On', readonly=True, copy=False)
    closed_date = fields.Datetime(string='Closed On', readonly=True, copy=False)
    sla_paused_at = fields.Datetime(string='SLA Paused At', readonly=True, copy=False)
    response_breach_notified = fields.Boolean(default=False, copy=False)
    resolution_breach_notified = fields.Boolean(default=False, copy=False)
    sla_response_status = fields.Selection([
        ('on_track', 'On Track'),
        ('warning', 'Warning'),
        ('breached', 'Breached'),
        ('met', 'Met'),
        ('na', 'N/A'),
    ], string='Response SLA', compute='_compute_sla_status')
    sla_resolution_status = fields.Selection([
        ('on_track', 'On Track'),
        ('warning', 'Warning'),
        ('breached', 'Breached'),
        ('met', 'Met'),
        ('na', 'N/A'),
    ], string='Resolution SLA', compute='_compute_sla_status')
    is_overdue = fields.Boolean(
        string='Overdue',
        compute='_compute_is_overdue',
        search='_search_is_overdue',
    )

    # ------------------------------------------------------------
    # Integration
    # ------------------------------------------------------------
    damage_report_ids = fields.One2many(
        'it_asset.damage_report',
        'ticket_id',
        string='Damage Reports',
        copy=False,
    )
    damage_report_count = fields.Integer(
        string='Damage Report Count',
        compute='_compute_damage_report_count',
    )

    # ------------------------------------------------------------
    # Defaults / onchange
    # ------------------------------------------------------------
    @api.model
    def _default_category(self):
        category = self.env['it_asset.ticket.category'].search([('code', '=', 'other')], limit=1)
        category = category or self.env['it_asset.ticket.category'].search([], limit=1)
        return category.id if category else False

    @api.onchange('category_id')
    def _onchange_category_id(self):
        if self.category_id.default_ticket_type:
            self.ticket_type = self.category_id.default_ticket_type

    @api.onchange('asset_id')
    def _onchange_asset_id(self):
        if not self.asset_id:
            return
        if self.asset_id.unit_id:
            self.unit_id = self.asset_id.unit_id
        if self.asset_id.room:
            self.location_detail = self.asset_id.room

    # ------------------------------------------------------------
    # Create / write
    # ------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su and not self._is_agent():
            for vals in vals_list:
                if vals.get('assigned_to_id') or vals.get('state') not in (
                    None, False, 'new',
                ):
                    raise AccessError(_(
                        "Only IT ticket agents can assign a ticket or set its workflow state."
                    ))
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == _('New'):
                vals['name'] = self._generate_ticket_name()
            if (
                not vals.get('reported_by_id')
                and not self.env.context.get('skip_ticket_reporter_default')
            ):
                vals['reported_by_id'] = self.env.user.employee_id.id
            if vals.get('assigned_to_id') and (vals.get('state') or 'new') == 'new':
                vals['state'] = 'assigned'
            if vals.get('state') == 'assigned' and vals.get('assigned_to_id') and not vals.get('assigned_date'):
                vals['assigned_date'] = fields.Datetime.now()

        records = super().create(vals_list)

        for ticket in records:
            if not ticket.assigned_to_id and ticket.category_id.default_assignee_id:
                ticket.sudo().with_context(skip_ticket_workflow=True).write({
                    'assigned_to_id': ticket.category_id.default_assignee_id.id,
                    'assigned_date': fields.Datetime.now(),
                    'state': 'assigned' if ticket.state == 'new' else ticket.state,
                })
            ticket.sudo()._apply_ticket_sla()
            ticket.sudo()._subscribe_reporter()
        return records

    def write(self, vals):
        if self.env.context.get('skip_ticket_workflow') and self.env.su:
            return super().write(vals)

        if not self.env.su and not self._is_agent():
            if 'reported_by_id' in vals:
                for ticket in self:
                    if vals.get('reported_by_id') != ticket.reported_by_id.id:
                        raise AccessError(_(
                            "Only IT ticket agents can change the reporter."
                        ))
            if 'state' in vals:
                for ticket in self:
                    if vals.get('state') != ticket.state:
                        raise AccessError(_(
                            "Only IT ticket agents can change the ticket status."
                        ))
            if 'assigned_to_id' in vals:
                for ticket in self:
                    new_assignee = vals.get('assigned_to_id') or False
                    if new_assignee != ticket.assigned_to_id.id:
                        raise AccessError(_(
                            "Only IT ticket agents can assign a ticket."
                        ))
            agent_only = {
                'assigned_date',
                'first_response_date', 'resolved_date', 'resolved_by_id',
                'closed_date', 'sla_id', 'response_deadline',
                'resolution_deadline', 'sla_paused_at', 'pending_reason',
                'response_breach_notified', 'resolution_breach_notified',
                'reopen_count', 'company_id',
            }
            for field in agent_only:
                if field not in vals:
                    continue
                for ticket in self:
                    current = ticket[field]
                    if hasattr(current, 'id') and not isinstance(current, int):
                        current = current.id or False
                    new_value = vals[field]
                    if hasattr(new_value, 'id') and not isinstance(new_value, int):
                        new_value = new_value.id or False
                    if (new_value or False) != (current or False):
                        raise AccessError(_(
                            "Only IT ticket agents can change workflow fields."
                        ))

        old_data = {
            ticket.id: {
                'state': ticket.state,
                'paused_at': ticket.sla_paused_at,
            }
            for ticket in self
        }

        result = super().write(vals)

        for ticket in self:
            old_state = old_data[ticket.id]['state']
            new_state = ticket.state
            updates = {}

            # A ticket with an assignee is considered assigned; removing the
            # assignee from an assigned ticket sends it back to the queue.
            if new_state == 'new' and ticket.assigned_to_id:
                new_state = 'assigned'
                updates['state'] = 'assigned'
            elif new_state == 'assigned' and not ticket.assigned_to_id:
                new_state = 'new'
                updates.update({'state': 'new', 'assigned_date': False})

            if new_state == 'assigned' and not ticket.assigned_date:
                updates['assigned_date'] = fields.Datetime.now()

            if new_state in ('in_progress', 'pending', 'resolved', 'closed') and not ticket.first_response_date:
                updates['first_response_date'] = fields.Datetime.now()

            if old_state == 'pending' and new_state != 'pending' and ticket.sla_paused_at:
                updates.update(ticket._resume_sla())

            if new_state == 'pending' and old_state != 'pending' and not ticket.sla_paused_at:
                updates['sla_paused_at'] = fields.Datetime.now()

            if new_state == 'resolved':
                updates['resolved_date'] = ticket.resolved_date or fields.Datetime.now()
                updates['resolved_by_id'] = ticket.resolved_by_id.id or self.env.user.employee_id.id or False

            if new_state == 'closed':
                updates['resolved_date'] = ticket.resolved_date or fields.Datetime.now()
                updates['closed_date'] = ticket.closed_date or fields.Datetime.now()

            if new_state == 'cancelled':
                updates['sla_paused_at'] = False

            if old_state in ('resolved', 'closed') and new_state in ('new', 'assigned', 'in_progress', 'pending'):
                updates.update({
                    'resolved_date': False,
                    'closed_date': False,
                    'resolved_by_id': False,
                    'pending_reason': False,
                    'sla_paused_at': False,
                    'response_breach_notified': False,
                    'resolution_breach_notified': False,
                    'reopen_count': ticket.reopen_count + 1,
                })
                if ticket.sla_id:
                    updates['resolution_deadline'] = ticket.sla_id._add_working_hours(
                        fields.Datetime.now(), ticket.sla_id.resolution_hours
                    )
                else:
                    updates['resolution_deadline'] = False

            if updates:
                ticket.sudo().with_context(skip_ticket_workflow=True).write(updates)

        # Recompute SLA only while the ticket has not received its first response.
        if 'priority' in vals or 'category_id' in vals:
            for ticket in self:
                if not ticket.first_response_date and ticket.state in ('new', 'assigned'):
                    ticket._apply_ticket_sla(start_dt=fields.Datetime.now())

        return result

    def _generate_ticket_name(self):
        sequence = self.env['ir.sequence'].next_by_code('it_asset.ticket') or _('New')
        if sequence == _('New'):
            return sequence
        now = fields.Datetime.now()
        roman_map = {
            1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI',
            7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 11: 'XI', 12: 'XII',
        }
        if sequence.count('/') < 2:
            return f"{sequence}/{roman_map.get(now.month, 'I')}/TKT/GSI-IT/{now.year}"
        return sequence

    def _subscribe_reporter(self):
        self.ensure_one()
        if not self.reported_by_id:
            return
        partner = self.reported_by_id.user_id.partner_id
        if partner:
            self.message_subscribe(partner_ids=partner.ids)

    # ------------------------------------------------------------
    # SLA engine
    # ------------------------------------------------------------
    def _find_sla(self):
        self.ensure_one()
        sla_model = self.env['it_asset.ticket.sla']
        base_domain = [('priority', '=', self.priority), ('active', '=', True)]
        domains = []
        if self.category_id:
            if self.company_id:
                domains.append([
                    ('category_id', '=', self.category_id.id),
                    ('company_id', '=', self.company_id.id),
                ])
            domains.append([
                ('category_id', '=', self.category_id.id),
                ('company_id', '=', False),
            ])
        if self.company_id:
            domains.append([
                ('category_id', '=', False),
                ('company_id', '=', self.company_id.id),
            ])
        domains.append([
            ('category_id', '=', False),
            ('company_id', '=', False),
        ])
        for domain in domains:
            sla = sla_model.search(base_domain + domain, limit=1)
            if sla:
                return sla
        return sla_model.browse()

    def _apply_ticket_sla(self, start_dt=None):
        for ticket in self:
            sla = ticket._find_sla()
            ticket_start = start_dt or ticket.create_date or fields.Datetime.now()
            if not sla:
                ticket.sudo().with_context(skip_ticket_workflow=True).write({
                    'sla_id': False,
                    'response_deadline': False,
                    'resolution_deadline': False,
                    'sla_paused_at': False,
                })
                continue
            if ticket.company_id:
                sla = sla.with_company(ticket.company_id)
            ticket.sudo().with_context(skip_ticket_workflow=True).write({
                'sla_id': sla.id,
                'response_deadline': sla._add_working_hours(ticket_start, sla.response_hours),
                'resolution_deadline': sla._add_working_hours(ticket_start, sla.resolution_hours),
                'response_breach_notified': False,
                'resolution_breach_notified': False,
            })

    def _resume_sla(self):
        self.ensure_one()
        if not self.sla_paused_at:
            return {}
        now = fields.Datetime.now()
        sla = self.sla_id
        if sla and self.company_id:
            sla = sla.with_company(self.company_id)
        if sla:
            paused_hours = sla._count_working_hours(self.sla_paused_at, now)
        else:
            paused_hours = max(0.0, (now - self.sla_paused_at).total_seconds() / 3600.0)
        deadline = self.resolution_deadline
        if deadline and paused_hours > 0:
            if sla:
                deadline = sla._add_working_hours(deadline, paused_hours)
            else:
                deadline = deadline + timedelta(hours=paused_hours)
        return {
            'sla_paused_at': False,
            'resolution_deadline': deadline,
        }

    def _get_sla_status(self, deadline, done_date):
        self.ensure_one()
        if not deadline or self.state == 'cancelled':
            return 'na'
        if done_date:
            return 'met' if done_date <= deadline else 'breached'
        now = fields.Datetime.now()
        if now > deadline:
            return 'breached'
        warning_hours = self.sla_id.warning_hours if self.sla_id else 1.0
        if (deadline - now).total_seconds() <= (warning_hours or 0.0) * 3600.0:
            return 'warning'
        return 'on_track'

    @api.depends(
        'state', 'sla_id', 'sla_id.warning_hours',
        'response_deadline', 'first_response_date',
        'resolution_deadline', 'resolved_date', 'closed_date',
    )
    def _compute_sla_status(self):
        for ticket in self:
            ticket.sla_response_status = ticket._get_sla_status(
                ticket.response_deadline, ticket.first_response_date
            )
            resolution_done = ticket.resolved_date
            if not resolution_done and ticket.state == 'closed':
                resolution_done = ticket.closed_date
            if ticket.state == 'pending' and not resolution_done:
                # The resolution clock is paused while waiting on a third party.
                ticket.sla_resolution_status = 'on_track'
            else:
                ticket.sla_resolution_status = ticket._get_sla_status(
                    ticket.resolution_deadline, resolution_done
                )

    @api.depends(
        'state', 'response_deadline', 'first_response_date',
        'resolution_deadline', 'resolved_date', 'closed_date',
        'sla_paused_at',
    )
    def _compute_is_overdue(self):
        now = fields.Datetime.now()
        for ticket in self:
            if ticket.state in ('resolved', 'closed', 'cancelled'):
                ticket.is_overdue = False
                continue
            response_late = bool(
                ticket.response_deadline
                and not ticket.first_response_date
                and ticket.response_deadline < now
            )
            resolution_late = bool(
                ticket.state != 'pending'
                and not ticket.sla_paused_at
                and ticket.resolution_deadline
                and ticket.resolution_deadline < now
            )
            ticket.is_overdue = response_late or resolution_late

    @api.model
    def _get_overdue_domain(self, now=None):
        """Return the domain of open tickets with a passed deadline."""
        now = now or fields.Datetime.now()
        return expression.AND([
            [('state', 'not in', ('resolved', 'closed', 'cancelled'))],
            expression.OR([
                expression.AND([
                    [('first_response_date', '=', False)],
                    [('response_deadline', '!=', False)],
                    [('response_deadline', '<', now)],
                ]),
                expression.AND([
                    [('state', '!=', 'pending')],
                    [('sla_paused_at', '=', False)],
                    [('resolution_deadline', '!=', False)],
                    [('resolution_deadline', '<', now)],
                ]),
            ]),
        ])

    def _search_is_overdue(self, operator, value):
        if operator not in ('=', '!='):
            raise UserError(_("Unsupported operator for the overdue filter."))
        now = fields.Datetime.now()
        want_overdue = (operator == '=' and value) or (operator == '!=' and not value)
        if want_overdue:
            return self._get_overdue_domain(now)
        not_overdue = expression.OR([
            [('state', 'in', ('resolved', 'closed', 'cancelled'))],
            expression.AND([
                [
                    '|',
                    ('first_response_date', '!=', False),
                    '|', ('response_deadline', '=', False), ('response_deadline', '>=', now),
                ],
                [
                    '|', ('state', '=', 'pending'),
                    '|', ('sla_paused_at', '!=', False),
                    '|', ('resolution_deadline', '=', False), ('resolution_deadline', '>=', now),
                ],
            ]),
        ])
        return not_overdue

    @api.depends('damage_report_ids')
    def _compute_damage_report_count(self):
        for ticket in self:
            ticket.damage_report_count = len(ticket.damage_report_ids)

    # ------------------------------------------------------------
    # Workflow actions
    # ------------------------------------------------------------
    def _is_agent(self):
        return self.env.user.has_group('it_asset.group_it_ticket_agent')

    def _check_agent(self):
        if not self._is_agent():
            raise AccessError(_(
                "Only IT ticket agents can perform this action."
            ))

    def action_assign_to_me(self):
        self._check_agent()
        employee = self.env.user.employee_id
        if not employee:
            raise UserError(_("Your user account is not linked to an employee record."))
        for ticket in self:
            if ticket.state not in ('new', 'assigned'):
                raise UserError(_("Only new or assigned tickets can be assigned."))
        self.write({
            'assigned_to_id': employee.id,
            'state': 'assigned',
        })

    def action_start(self):
        self._check_agent()
        for ticket in self:
            if ticket.state != 'assigned':
                raise UserError(_("Only assigned tickets can be started."))
            if not ticket.assigned_to_id:
                raise UserError(_("Assign this ticket to an agent before starting work."))
        self.write({'state': 'in_progress'})

    def action_set_pending(self):
        self._check_agent()
        for ticket in self:
            if ticket.state != 'in_progress':
                raise UserError(_("Only tickets in progress can be set to pending."))
        self.write({'state': 'pending'})

    def action_resume(self):
        self._check_agent()
        for ticket in self:
            if ticket.state != 'pending':
                raise UserError(_("Only pending tickets can be resumed."))
            if not ticket.assigned_to_id:
                raise UserError(_("Assign this ticket to an agent before resuming work."))
        self.write({'state': 'in_progress'})

    def action_resolve(self):
        self._check_agent()
        for ticket in self:
            if ticket.state not in ('in_progress', 'pending'):
                raise UserError(_("Only tickets in progress or pending can be resolved."))
            if not html2plaintext(ticket.resolution or '').strip():
                raise UserError(_("Please fill in the resolution before resolving the ticket."))
        self.write({
            'state': 'resolved',
            'resolved_by_id': self.env.user.employee_id.id or False,
        })

    def action_close(self):
        self._check_agent()
        for ticket in self:
            if ticket.state != 'resolved':
                raise UserError(_("Only resolved tickets can be closed."))
        self.write({'state': 'closed'})

    def action_reopen(self):
        for ticket in self:
            if ticket.state not in ('resolved', 'closed'):
                raise UserError(_("Only resolved or closed tickets can be reopened."))
        for ticket in self:
            new_state = 'in_progress' if ticket.assigned_to_id else 'new'
            ticket.sudo().write({'state': new_state})

    def action_cancel(self):
        for ticket in self:
            if ticket.state in ('resolved', 'closed', 'cancelled'):
                raise UserError(_("This ticket can no longer be cancelled."))
        # Requesters may cancel their own ticket; sudo() bypasses the
        # agent-only workflow field guard after the record rule/state check.
        self.sudo().write({'state': 'cancelled'})

    def action_create_damage_report(self):
        self.ensure_one()
        if not self.asset_id:
            raise UserError(_("Link an asset before creating a damage report."))
        if not self.reported_by_id:
            raise UserError(_(
                "Link a reporter (employee) before creating a damage report."
            ))
        return {
            'name': _('Damage Report'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.damage_report',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_ticket_id': self.id,
                'default_asset_id': self.asset_id.id,
                'default_employee_id': self.reported_by_id.id,
                'default_description': html2plaintext(self.description or ''),
            },
        }

    def action_view_damage_reports(self):
        self.ensure_one()
        return {
            'name': _('Damage Reports'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.damage_report',
            'view_mode': 'list,form',
            'domain': [('ticket_id', '=', self.id)],
            'context': {'default_ticket_id': self.id, 'default_asset_id': self.asset_id.id},
        }

    # ------------------------------------------------------------
    # Cron
    # ------------------------------------------------------------
    @api.model
    def _cron_ticket_sla_check(self):
        now = fields.Datetime.now()
        base_domain = [
            ('state', 'not in', ('resolved', 'closed', 'cancelled')),
        ]

        response_breaches = self.sudo().search(base_domain + [
            ('first_response_date', '=', False),
            ('response_deadline', '!=', False),
            ('response_deadline', '<', now),
            ('response_breach_notified', '=', False),
        ])
        for ticket in response_breaches:
            ticket.message_post(body=_(
                "SLA response deadline breached for ticket %(ticket)s.",
                ticket=ticket.name,
            ))
            ticket._notify_assignee(
                summary=_('SLA response breached: %s', ticket.name),
                note=_('The first response deadline for this ticket has been exceeded.'),
            )
            ticket.sudo().with_context(skip_ticket_workflow=True).write({
                'response_breach_notified': True,
            })

        resolution_breaches = self.sudo().search(base_domain + [
            ('state', '!=', 'pending'),
            ('sla_paused_at', '=', False),
            ('resolution_deadline', '!=', False),
            ('resolution_deadline', '<', now),
            ('resolution_breach_notified', '=', False),
        ])
        for ticket in resolution_breaches:
            ticket.message_post(body=_(
                "SLA resolution deadline breached for ticket %(ticket)s.",
                ticket=ticket.name,
            ))
            ticket._notify_assignee(
                summary=_('SLA resolution breached: %s', ticket.name),
                note=_('The resolution deadline for this ticket has been exceeded.'),
            )
            ticket.sudo().with_context(skip_ticket_workflow=True).write({
                'resolution_breach_notified': True,
            })

    @api.model
    def _cron_auto_close_tickets(self):
        parameter = self.env['ir.config_parameter'].sudo().get_param(
            'it_asset.ticket_auto_close_days', '7'
        )
        try:
            days = int(parameter)
        except (TypeError, ValueError):
            days = 7
        if days <= 0:
            return
        deadline = fields.Datetime.now() - timedelta(days=days)
        tickets = self.sudo().search([
            ('state', '=', 'resolved'),
            ('resolved_date', '!=', False),
            ('resolved_date', '<=', deadline),
        ])
        for ticket in tickets:
            ticket.message_post(body=_(
                "Ticket automatically closed after %(days)s day(s) in resolved state.",
                days=days,
            ))
            ticket.write({'state': 'closed'})

    def _notify_assignee(self, summary, note):
        self.ensure_one()
        employee = self.assigned_to_id or self.category_id.default_assignee_id
        if employee and employee.user_id:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=employee.user_id.id,
                summary=summary,
                note=note,
            )


class ITAsset(models.Model):
    _inherit = 'it_asset.asset'

    ticket_ids = fields.One2many('it_asset.ticket', 'asset_id', string='Tickets', copy=False)
    ticket_count = fields.Integer(string='Ticket Count', compute='_compute_ticket_count')

    @api.depends('ticket_ids')
    def _compute_ticket_count(self):
        for asset in self:
            asset.ticket_count = len(asset.ticket_ids)

    def action_view_tickets(self):
        self.ensure_one()
        return {
            'name': _('Tickets'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.ticket',
            'view_mode': 'list,form',
            'domain': [('asset_id', '=', self.id)],
            'context': {'default_asset_id': self.id},
        }


class ITAssetDamageReport(models.Model):
    _inherit = 'it_asset.damage_report'

    ticket_id = fields.Many2one(
        'it_asset.ticket',
        string='Helpdesk Ticket',
        ondelete='set null',
        index=True,
        copy=False,
    )

    def action_open_ticket(self):
        self.ensure_one()
        if not self.ticket_id:
            raise UserError(_("This damage report is not linked to a helpdesk ticket."))
        return {
            'name': _('Ticket'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.ticket',
            'res_id': self.ticket_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
