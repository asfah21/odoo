# -*- coding: utf-8 -*-
"""Multi-item asset return document.

A return can contain assets coming from both the single-asset Handover and the
multi-item Item Handover.  Assets are loaded from active assignment records;
accessories are copied from the source Handover (when present) and consumables
are copied from the source Item Handover.
"""

import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

_logger = logging.getLogger(__name__)

ROMAN_MONTHS = {
    1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI',
    7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 11: 'XI', 12: 'XII',
}


class ITAssetReturn(models.Model):
    _name = 'it_asset.asset_return'
    _description = 'Asset Return'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'it_asset.security.mixin']
    _order = 'return_date desc, id desc'

    name = fields.Char(
        string='Reference', required=True, copy=False, readonly=True,
        default=lambda self: _('New'),
    )
    sender_id = fields.Many2one(
        'hr.employee', string='Returned By', required=True,
        default=lambda self: self.env.user.employee_id,
    )
    department_id = fields.Many2one(
        'hr.department', string='Department',
        related='sender_id.department_id', readonly=True,
    )
    receiver_id = fields.Many2one(
        'hr.employee', string='Received By (IT)', required=True,
        default=lambda self: self.env.user.employee_id,
    )
    return_date = fields.Date(
        string='Return Date', required=True, default=fields.Date.context_today,
    )
    notes = fields.Text(string='Notes')
    signature = fields.Binary(
        string='Returned By Signature',
        help='Signature of the employee returning the items',
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('returned', 'Returned'),
    ], string='Status', default='draft', tracking=True, copy=False)

    line_ids = fields.One2many(
        'it_asset.asset_return.line', 'return_id', string='Items',
    )
    total_items = fields.Integer(
        string='Total Items', compute='_compute_total_items', store=True,
    )

    @api.depends('line_ids')
    def _compute_total_items(self):
        for record in self:
            record.total_items = len(record.line_ids)

    # ------------------------------------------------------------------
    # Create / write helpers
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not self.env.su and vals.get('state') not in (
                None, False, 'draft',
            ):
                raise UserError(_(
                    "Returns must be created as draft and confirmed through "
                    "the Confirm Return action."
                ))
            if not vals.get('name') or vals.get('name') == _('New'):
                seq = self.env['ir.sequence'].next_by_code(
                    'it_asset.asset_return'
                ) or _('New')
                if seq != _('New'):
                    return_date = (
                        fields.Date.to_date(vals.get('return_date'))
                        or fields.Date.today()
                    )
                    if seq.count('/') < 2:
                        vals['name'] = (
                            f"{seq}/{ROMAN_MONTHS.get(return_date.month, 'I')}"
                            f"/RET/GSI-IT/{return_date.year}"
                        )
                    else:
                        vals['name'] = seq
                else:
                    vals['name'] = seq
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su:
            if any(record.state == 'returned' for record in self):
                raise UserError(_(
                    "A confirmed return cannot be modified."
                ))
            if 'state' in vals:
                for record in self:
                    if vals.get('state') != record.state:
                        raise UserError(_(
                            "Use the Confirm Return action to change the "
                            "return status."
                        ))
        return super().write(vals)

    def unlink(self):
        if any(record.state == 'returned' for record in self):
            raise UserError(_(
                "A confirmed return cannot be deleted."
            ))
        return super().unlink()

    @api.model
    def _get_current_employee(self):
        employee = self.env.user.employee_id
        if not employee:
            employee = self.env['hr.employee'].search(
                [('user_id', '=', self.env.uid)], limit=1,
            )
        if not employee:
            raise UserError(_(
                "Your user is not linked to an employee. Please link an "
                "employee before creating a return."
            ))
        return employee

    def action_open_return(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Asset Return'),
            'res_model': 'it_asset.asset_return',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_print_return(self):
        self.ensure_one()
        self.check_access('read')
        return self.env.ref(
            'it_asset.action_report_asset_return'
        ).report_action(self)

    # ------------------------------------------------------------------
    # Loading items
    # ------------------------------------------------------------------

    def action_load_items(self):
        """Load all assets currently assigned to the returning employee.

        The source document is used to fill the informational source fields.
        Accessories are copied only when the latest source is a Handover.
        Consumables are not assignment based; they can be added from an Item
        Handover smart button or manually.
        """
        self.ensure_one()
        self._check_asset_officer()
        if self.state != 'draft':
            raise UserError(_("Items can only be loaded on a draft return."))
        if not self.sender_id:
            raise UserError(_("Please select the employee returning the items."))

        assignments = self.env['it_asset.assignment'].search([
            ('employee_id', '=', self.sender_id.id),
            ('state', '=', 'active'),
        ])
        existing_assets = self.line_ids.filtered(
            lambda line: line.item_type == 'asset' and line.asset_id
        ).mapped('asset_id')
        existing_accessories = self.line_ids.filtered(
            lambda line: line.source_accessory_id
        ).mapped('source_accessory_id')

        created = 0
        for assignment in assignments:
            asset = assignment.asset_id
            if not asset or asset.state == 'retired':
                continue

            source = self._get_latest_source(asset, self.sender_id)
            if asset not in existing_assets:
                self._add_asset_line(asset, source)
                existing_assets |= asset
                created += 1

            source_handover_id = source.get('source_handover_id')
            if source_handover_id:
                handover = self.env['it_asset.handover'].browse(
                    source_handover_id
                )
                for accessory in handover.accessory_ids:
                    if accessory in existing_accessories:
                        continue
                    if self._accessory_already_returned(accessory):
                        continue
                    self._add_accessory_line(accessory, handover)
                    existing_accessories |= accessory
                    created += 1

        if not created:
            raise UserError(_(
                "No new returnable items were found for this employee. "
                "All active items may already be in this return."
            ))
        return True

    def _get_latest_source(self, asset, employee):
        """Return the latest signed source document for an asset/employee."""
        self.ensure_one()
        if not asset or not employee:
            return {}

        handover = self.env['it_asset.handover'].search([
            ('asset_id', '=', asset.id),
            ('receiver_id', '=', employee.id),
            ('state', '=', 'signed'),
        ], order='handover_date desc, id desc', limit=1)

        item_lines = self.env['it_asset.item.handover.line'].search([
            ('asset_id', '=', asset.id),
            ('handover_id.receiver_id', '=', employee.id),
            ('handover_id.state', '=', 'signed'),
            ('item_type', '=', 'asset'),
        ])
        item_line = item_lines and max(
            item_lines,
            key=lambda line: (
                line.handover_id.handover_date or fields.Date.today(), line.id,
            ),
        )

        handover_date = (
            (handover.handover_date or fields.Date.today())
            if handover else fields.Date.today()
        )
        item_date = (
            (item_line.handover_id.handover_date or fields.Date.today())
            if item_line else fields.Date.today()
        )

        if item_line and (not handover or item_date >= handover_date):
            return {
                'source_type': 'item_handover',
                'source_item_handover_id': item_line.handover_id.id,
                'source_item_handover_line_id': item_line.id,
                'source_reference': item_line.handover_id.name,
            }
        if handover:
            return {
                'source_type': 'handover',
                'source_handover_id': handover.id,
                'source_reference': handover.name,
            }
        return {}

    def _accessory_already_returned(self, accessory):
        return bool(self.env['it_asset.asset_return.line'].search_count([
            ('source_accessory_id', '=', accessory.id),
            ('return_id.state', '=', 'returned'),
        ]))

    def _consumable_already_returned(self, item_handover_line):
        return bool(self.env['it_asset.asset_return.line'].search_count([
            ('source_item_handover_line_id', '=', item_handover_line.id),
            ('return_id.state', '=', 'returned'),
        ]))

    # ------------------------------------------------------------------
    # Line preparation
    # ------------------------------------------------------------------

    def _prepare_asset_line_vals(self, asset, source=None):
        self.ensure_one()
        source = source or {}
        return {
            'return_id': self.id,
            'item_type': 'asset',
            'asset_id': asset.id,
            'name': asset.asset_display_name or asset.name or _('Asset'),
            'quantity': 1.0,
            'condition': asset.condition or 'good',
            'serial_number': asset.lot_id.name or False,
            'source_type': source.get('source_type') or False,
            'source_handover_id': source.get('source_handover_id') or False,
            'source_item_handover_id': source.get('source_item_handover_id') or False,
            'source_item_handover_line_id': source.get('source_item_handover_line_id') or False,
            'source_accessory_id': False,
            'source_reference': source.get('source_reference') or False,
        }

    def _prepare_accessory_line_vals(self, accessory, handover):
        self.ensure_one()
        return {
            'return_id': self.id,
            'item_type': 'accessory',
            'name': accessory.name,
            'quantity': accessory.quantity,
            'condition': accessory.condition or 'good',
            'serial_number': accessory.serial_number or False,
            'source_type': 'handover',
            'source_handover_id': handover.id,
            'source_accessory_id': accessory.id,
            'source_reference': handover.name,
        }

    def _prepare_consumable_line_vals(self, item_handover_line):
        self.ensure_one()
        return {
            'return_id': self.id,
            'item_type': 'consumable',
            'consumable_id': item_handover_line.consumable_id.id,
            'name': item_handover_line.consumable_id.name or _('Consumable'),
            'quantity': item_handover_line.quantity,
            'condition': 'good',
            'serial_number': False,
            'source_type': 'item_handover',
            'source_item_handover_id': item_handover_line.handover_id.id,
            'source_item_handover_line_id': item_handover_line.id,
            'source_reference': item_handover_line.handover_id.name,
        }

    def _add_asset_line(self, asset, source=None):
        return self.env['it_asset.asset_return.line'].create(
            self._prepare_asset_line_vals(asset, source)
        )

    def _add_accessory_line(self, accessory, handover):
        return self.env['it_asset.asset_return.line'].create(
            self._prepare_accessory_line_vals(accessory, handover)
        )

    def _add_consumable_line(self, item_handover_line):
        return self.env['it_asset.asset_return.line'].create(
            self._prepare_consumable_line_vals(item_handover_line)
        )

    # ------------------------------------------------------------------
    # Confirmation
    # ------------------------------------------------------------------

    def action_confirm(self):
        self.ensure_one()
        self._check_asset_officer()
        if self.state != 'draft':
            raise UserError(_("Only draft returns can be confirmed."))
        if not self.line_ids:
            raise ValidationError(_(
                "Please add at least one item to return."
            ))

        for line in self.line_ids:
            line._validate_return()

        # The line processing is atomic with this state change: if any stock
        # operation fails, the transaction rolls the whole return back.
        self.sudo().write({'state': 'returned'})
        for line in self.line_ids:
            line._process_return()

        counts = {
            'assets': len(self.line_ids.filtered(
                lambda line: line.item_type == 'asset'
            )),
            'accessories': len(self.line_ids.filtered(
                lambda line: line.item_type == 'accessory'
            )),
            'consumables': len(self.line_ids.filtered(
                lambda line: line.item_type == 'consumable'
            )),
        }
        self.sudo().message_post(body=_(
            "Return confirmed: %(assets)s asset(s), "
            "%(accessories)s accessory(ies), "
            "%(consumables)s consumable(s)."
        ) % counts)
        return True


class ITAssetReturnLine(models.Model):
    _name = 'it_asset.asset_return.line'
    _description = 'Asset Return Line'
    _order = 'id asc'

    return_id = fields.Many2one(
        'it_asset.asset_return', string='Return', required=True,
        ondelete='cascade',
    )
    item_type = fields.Selection([
        ('asset', 'Asset'),
        ('accessory', 'Accessory / Perintilan'),
        ('consumable', 'Consumable'),
    ], string='Item Type', required=True, default='asset')

    asset_id = fields.Many2one(
        'it_asset.asset', string='Asset', ondelete='restrict',
        domain="[('state', 'not in', ['retired'])]",
    )
    consumable_id = fields.Many2one(
        'it_asset.consumable', string='Consumable', ondelete='restrict',
    )
    name = fields.Char(string='Item Name', required=True)
    quantity = fields.Float(string='Quantity', default=1.0, required=True)
    condition = fields.Selection([
        ('good', 'Good'),
        ('degraded', 'Degraded'),
        ('broken', 'Broken'),
    ], string='Condition', default='good', required=True)
    serial_number = fields.Char(string='Serial / Part Number')
    notes = fields.Text(string='Notes')

    source_type = fields.Selection([
        ('handover', 'Handover'),
        ('item_handover', 'Item Handover'),
    ], string='Source Type', readonly=True)
    source_handover_id = fields.Many2one(
        'it_asset.handover', string='Source Handover', readonly=True,
        ondelete='set null',
    )
    source_item_handover_id = fields.Many2one(
        'it_asset.item.handover', string='Source Item Handover',
        readonly=True, ondelete='set null',
    )
    source_item_handover_line_id = fields.Many2one(
        'it_asset.item.handover.line', string='Source Item Handover Line',
        readonly=True, ondelete='set null',
    )
    source_accessory_id = fields.Many2one(
        'it_asset.handover.accessory', string='Source Accessory',
        readonly=True, ondelete='set null',
    )
    source_reference = fields.Char(string='Source Reference', readonly=True)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            return_id = vals.get('return_id')
            if return_id:
                parent = self.env['it_asset.asset_return'].browse(return_id)
                if parent.exists() and parent.state == 'returned':
                    raise UserError(_(
                        "Items cannot be added to a confirmed return."
                    ))

            item_type = vals.get('item_type')
            if not item_type:
                if vals.get('asset_id'):
                    item_type = 'asset'
                elif vals.get('consumable_id'):
                    item_type = 'consumable'
                elif vals.get('source_item_handover_line_id'):
                    source_line = self.env[
                        'it_asset.item.handover.line'
                    ].browse(vals['source_item_handover_line_id'])
                    item_type = source_line.item_type or 'asset'
                elif vals.get('source_accessory_id') or vals.get('name'):
                    item_type = 'accessory'
            if item_type:
                vals['item_type'] = item_type

            asset_id = vals.get('asset_id')
            if item_type == 'asset' and asset_id:
                asset = self.env['it_asset.asset'].browse(asset_id)
                if not vals.get('name'):
                    vals['name'] = asset.asset_display_name or asset.name
                if not vals.get('serial_number'):
                    vals['serial_number'] = asset.lot_id.name or False
                if not vals.get('condition'):
                    vals['condition'] = asset.condition or 'good'
                if not vals.get('quantity'):
                    vals['quantity'] = 1.0

            accessory_id = vals.get('source_accessory_id')
            if accessory_id:
                accessory = self.env['it_asset.handover.accessory'].browse(
                    accessory_id
                )
                if not vals.get('name'):
                    vals['name'] = accessory.name
                if not vals.get('quantity'):
                    vals['quantity'] = accessory.quantity
                if not vals.get('condition'):
                    vals['condition'] = accessory.condition or 'good'
                if not vals.get('serial_number'):
                    vals['serial_number'] = accessory.serial_number or False
                if not vals.get('source_handover_id'):
                    vals['source_handover_id'] = accessory.handover_id.id
                if not vals.get('source_type'):
                    vals['source_type'] = 'handover'

            source_line_id = vals.get('source_item_handover_line_id')
            if source_line_id:
                source_line = self.env[
                    'it_asset.item.handover.line'
                ].browse(source_line_id)
                if not vals.get('source_item_handover_id'):
                    vals['source_item_handover_id'] = source_line.handover_id.id
                if not vals.get('source_type'):
                    vals['source_type'] = 'item_handover'
                if not vals.get('item_type'):
                    vals['item_type'] = source_line.item_type or 'asset'
                if source_line.item_type == 'consumable':
                    if not vals.get('consumable_id'):
                        vals['consumable_id'] = source_line.consumable_id.id
                    if not vals.get('quantity'):
                        vals['quantity'] = source_line.quantity
                if (source_line.item_type == 'asset'
                        and not vals.get('asset_id')):
                    asset = source_line.asset_id
                    vals['asset_id'] = asset.id
                    if not vals.get('name'):
                        vals['name'] = (
                            asset.asset_display_name or asset.name
                        )
                    if not vals.get('serial_number'):
                        vals['serial_number'] = asset.lot_id.name or False
                    if not vals.get('condition'):
                        vals['condition'] = asset.condition or 'good'
                    if not vals.get('quantity'):
                        vals['quantity'] = 1.0

            consumable_id = vals.get('consumable_id')
            if consumable_id and not vals.get('name'):
                consumable = self.env['it_asset.consumable'].browse(
                    consumable_id
                )
                vals['name'] = consumable.name

            if not vals.get('source_type'):
                if vals.get('source_handover_id'):
                    vals['source_type'] = 'handover'
                elif vals.get('source_item_handover_id'):
                    vals['source_type'] = 'item_handover'

            if not vals.get('source_reference'):
                if vals.get('source_handover_id'):
                    vals['source_reference'] = self.env[
                        'it_asset.handover'
                    ].browse(vals['source_handover_id']).name
                elif vals.get('source_item_handover_id'):
                    vals['source_reference'] = self.env[
                        'it_asset.item.handover'
                    ].browse(vals['source_item_handover_id']).name

        return super().create(vals_list)

    def write(self, vals):
        if any(record.return_id.state != 'draft' for record in self):
            raise UserError(_(
                "Items on a confirmed return cannot be modified."
            ))
        if vals.get('asset_id') and not vals.get('name'):
            asset = self.env['it_asset.asset'].browse(vals['asset_id'])
            vals['name'] = asset.asset_display_name or asset.name
            if not vals.get('serial_number'):
                vals['serial_number'] = asset.lot_id.name or False
            if not vals.get('condition'):
                vals['condition'] = asset.condition or 'good'
        if vals.get('consumable_id') and not vals.get('name'):
            consumable = self.env['it_asset.consumable'].browse(
                vals['consumable_id']
            )
            vals['name'] = consumable.name
        return super().write(vals)

    def unlink(self):
        if any(record.return_id.state != 'draft' for record in self):
            raise UserError(_(
                "Items on a confirmed return cannot be deleted."
            ))
        return super().unlink()

    # ------------------------------------------------------------------
    # Onchanges
    # ------------------------------------------------------------------

    def _source_matches_item_type(self):
        """Return whether the current source links belong to the line type."""
        if self.source_accessory_id:
            return self.item_type == 'accessory'
        if self.source_item_handover_line_id:
            return self.item_type == self.source_item_handover_line_id.item_type
        if self.source_handover_id:
            return self.item_type == 'asset'
        if self.source_item_handover_id:
            return self.item_type in ('asset', 'consumable')
        return True

    def _clear_source_fields(self):
        self.source_type = False
        self.source_handover_id = False
        self.source_item_handover_id = False
        self.source_item_handover_line_id = False
        self.source_accessory_id = False
        self.source_reference = False

    @api.onchange('item_type')
    def _onchange_item_type(self):
        if self.item_type != 'asset':
            self.asset_id = False
        if self.item_type != 'consumable':
            self.consumable_id = False
        if self.item_type == 'asset':
            self.quantity = 1.0
            self.name = self.asset_id.asset_display_name if self.asset_id else False
        elif self.item_type == 'accessory':
            self.name = False
            self.quantity = 1.0
            self.condition = 'good'
            self.serial_number = False
        elif self.item_type == 'consumable':
            self.name = self.consumable_id.name if self.consumable_id else False
            self.quantity = 1.0
            self.condition = 'good'
            self.serial_number = False
        if not self._source_matches_item_type():
            self._clear_source_fields()

    @api.onchange('asset_id')
    def _onchange_asset_id(self):
        if not self.asset_id:
            if self.item_type == 'asset':
                self._clear_source_fields()
            return
        self.item_type = 'asset'
        self.consumable_id = False
        self.name = self.asset_id.asset_display_name or self.asset_id.name
        self.quantity = 1.0
        self.condition = self.asset_id.condition or 'good'
        self.serial_number = self.asset_id.lot_id.name or False
        if self.return_id and self.return_id.sender_id:
            source = self.return_id._get_latest_source(
                self.asset_id, self.return_id.sender_id
            )
            self.source_type = source.get('source_type') or False
            self.source_handover_id = source.get('source_handover_id') or False
            self.source_item_handover_id = source.get('source_item_handover_id') or False
            self.source_item_handover_line_id = source.get('source_item_handover_line_id') or False
            self.source_accessory_id = False
            self.source_reference = source.get('source_reference') or False

    @api.onchange('consumable_id')
    def _onchange_consumable_id(self):
        if not self.consumable_id:
            if self.item_type == 'consumable':
                self._clear_source_fields()
            return
        self.item_type = 'consumable'
        self.asset_id = False
        self.name = self.consumable_id.name
        self.quantity = 1.0
        self.condition = 'good'
        self.serial_number = False
        if not self._source_matches_item_type():
            self._clear_source_fields()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @api.constrains('return_id', 'item_type', 'asset_id', 'consumable_id',
                    'name', 'quantity', 'source_accessory_id',
                    'source_handover_id', 'source_item_handover_line_id')
    def _check_line_values(self):
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_("Quantity must be greater than 0."))

            if (record.source_accessory_id
                    and record.item_type != 'accessory'):
                raise ValidationError(_(
                    "An accessory source line must have Item Type Accessory."
                ))
            if (record.source_handover_id and not record.source_accessory_id
                    and record.item_type != 'asset'):
                raise ValidationError(_(
                    "A Handover source line must have Item Type Asset."
                ))
            if record.source_item_handover_line_id:
                source_type = record.source_item_handover_line_id.item_type
                if record.item_type != source_type:
                    raise ValidationError(_(
                        "The return line type does not match its source Item "
                        "Handover line."
                    ))

            if record.item_type == 'asset':
                if not record.asset_id:
                    raise ValidationError(_(
                        "Please select an Asset for this return line."
                    ))
                if record.consumable_id:
                    raise ValidationError(_(
                        "Select either an Asset or a Consumable, not both."
                    ))
                if record.return_id:
                    duplicate = self.search_count([
                        ('return_id', '=', record.return_id.id),
                        ('asset_id', '=', record.asset_id.id),
                        ('id', '!=', record.id),
                    ])
                    if duplicate:
                        raise ValidationError(_(
                            "Asset '%s' can only be added once per return."
                        ) % record.asset_id.display_name)

            elif record.item_type == 'consumable':
                if not record.consumable_id:
                    raise ValidationError(_(
                        "Please select a Consumable for this return line."
                    ))
                if record.asset_id:
                    raise ValidationError(_(
                        "Select either an Asset or a Consumable, not both."
                    ))

            elif record.item_type == 'accessory':
                if not record.name:
                    raise ValidationError(_(
                        "Please enter the accessory name."
                    ))
                if record.asset_id or record.consumable_id:
                    raise ValidationError(_(
                        "An accessory line cannot contain an Asset or "
                        "Consumable."
                    ))

    def _validate_return(self):
        self.ensure_one()
        if self.item_type == 'asset':
            if not self.asset_id:
                raise ValidationError(_("Please select an Asset."))
            if self.asset_id.state == 'retired':
                raise ValidationError(_(
                    "Asset '%s' is retired and cannot be returned."
                ) % self.asset_id.display_name)
            if not self.return_id.sender_id:
                raise ValidationError(_("Please select the employee returning the items."))
            if self.asset_id.employee_id.id != self.return_id.sender_id.id:
                raise ValidationError(_(
                    "Asset '%s' is not assigned to %s."
                ) % (self.asset_id.display_name, self.return_id.sender_id.display_name))
            assignment = self.env['it_asset.assignment'].search([
                ('asset_id', '=', self.asset_id.id),
                ('employee_id', '=', self.return_id.sender_id.id),
                ('state', '=', 'active'),
            ], limit=1)
            if not assignment:
                raise ValidationError(_(
                    "Asset '%s' has no active assignment for %s."
                ) % (self.asset_id.display_name, self.return_id.sender_id.display_name))
            if self.source_handover_id:
                if self.source_handover_id.state != 'signed':
                    raise ValidationError(_(
                        "The source Handover is not signed."
                    ))
                if (self.source_handover_id.receiver_id.id !=
                        self.return_id.sender_id.id):
                    raise ValidationError(_(
                        "The source Handover does not belong to the selected "
                        "employee."
                    ))
                if self.source_handover_id.asset_id.id != self.asset_id.id:
                    raise ValidationError(_(
                        "The source Handover does not match the selected asset."
                    ))
            if self.source_item_handover_id:
                if self.source_item_handover_id.state != 'signed':
                    raise ValidationError(_(
                        "The source Item Handover is not signed."
                    ))
                if (self.source_item_handover_id.receiver_id.id !=
                        self.return_id.sender_id.id):
                    raise ValidationError(_(
                        "The source Item Handover does not belong to the "
                        "selected employee."
                    ))
            if self.source_item_handover_line_id:
                source_line = self.source_item_handover_line_id
                if source_line.handover_id.id != self.source_item_handover_id.id:
                    raise ValidationError(_(
                        "The source Item Handover line does not match the "
                        "source Item Handover."
                    ))
                if source_line.item_type != 'asset':
                    raise ValidationError(_(
                        "The selected source Item Handover line is not an asset."
                    ))
                if source_line.asset_id.id != self.asset_id.id:
                    raise ValidationError(_(
                        "The source Item Handover line does not match the "
                        "selected asset."
                    ))

        elif self.item_type == 'accessory':
            if not self.name:
                raise ValidationError(_("Please enter the accessory name."))
            if self.source_accessory_id:
                source_handover = self.source_accessory_id.handover_id
                if source_handover.state != 'signed':
                    raise ValidationError(_(
                        "The source Handover is not signed."
                    ))
                if (self.source_handover_id
                        and self.source_handover_id != source_handover):
                    raise ValidationError(_(
                        "The source accessory does not match the source "
                        "Handover."
                    ))
                if (source_handover.receiver_id.id !=
                        self.return_id.sender_id.id):
                    raise ValidationError(_(
                        "The source accessory does not belong to the selected employee."
                    ))
                duplicate = self.search_count([
                    ('return_id', '=', self.return_id.id),
                    ('source_accessory_id', '=', self.source_accessory_id.id),
                    ('id', '!=', self.id),
                ])
                if duplicate or self._accessory_already_returned(
                    self.source_accessory_id
                ):
                    raise ValidationError(_(
                        "Accessory '%s' has already been returned."
                    ) % self.source_accessory_id.name)

        elif self.item_type == 'consumable':
            if not self.consumable_id:
                raise ValidationError(_("Please select a Consumable."))
            if self.source_item_handover_line_id:
                source_line = self.source_item_handover_line_id
                source_handover = source_line.handover_id
                if source_handover.state != 'signed':
                    raise ValidationError(_(
                        "The source Item Handover is not signed."
                    ))
                if (self.source_item_handover_id
                        and self.source_item_handover_id != source_handover):
                    raise ValidationError(_(
                        "The source Item Handover line does not match the "
                        "source Item Handover."
                    ))
                if (source_handover.receiver_id.id !=
                        self.return_id.sender_id.id):
                    raise ValidationError(_(
                        "The source Item Handover does not belong to the "
                        "selected employee."
                    ))
                if source_line.item_type != 'consumable':
                    raise ValidationError(_(
                        "The selected source Item Handover line is not a "
                        "consumable."
                    ))
                if source_line.consumable_id.id != self.consumable_id.id:
                    raise ValidationError(_(
                        "The source Item Handover line does not match the "
                        "selected consumable."
                    ))
                duplicate = self.search_count([
                    ('return_id', '=', self.return_id.id),
                    ('source_item_handover_line_id', '=', source_line.id),
                    ('id', '!=', self.id),
                ])
                if duplicate or self._consumable_already_returned(source_line):
                    raise ValidationError(_(
                        "Consumable '%s' from this Item Handover has already been returned."
                    ) % self.name)

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------

    def _process_return(self):
        self.ensure_one()
        if self.item_type == 'asset':
            self._return_asset()
        elif self.item_type == 'consumable':
            self._return_consumable_stock()

    def _return_asset(self):
        self.ensure_one()
        asset = self.asset_id
        if not asset:
            raise ValidationError(_("The return line has no asset."))

        return_date = self.return_id.return_date or fields.Date.context_today(self)
        was_stockable = asset._is_stockable()
        was_stock_synced = asset.is_stock_synced
        original_state = asset.state

        # Keep the assignment history's return date in sync with the document.
        asset.sudo()._close_active_assignments(return_date=return_date)

        # Do not let asset.write() trigger its automatic stock return; this
        # document is the source of truth and controls the date/transaction.
        asset.sudo().with_context(skip_stock_move=True).write({
            'employee_id': False,
            'unit_id': False,
            'is_stock_synced': False,
        })

        if was_stockable and (
            was_stock_synced
            or asset._has_lot_quantity_in_location(
                asset._get_it_location('it_user')
            )
        ):
            asset.sudo()._trigger_stock_return(self.return_id.sender_id)

        # An out-of-service asset remains out of service.  Clearing its owner
        # above normalizes the status to Available, so put the maintenance
        # flag back with the same trusted context used by Damage Reports.
        if original_state == 'maintenance':
            asset.sudo().with_context(
                from_damage_report=True, skip_stock_move=True,
            ).write({'state': 'maintenance'})

        _logger.info(
            "Asset %s returned by %s via %s",
            asset.name, self.return_id.sender_id.name, self.return_id.name,
        )

    def _return_consumable_stock(self):
        """Move the returned consumable quantity from Consumed back to IT."""
        self.ensure_one()
        consumable = self.consumable_id
        if not consumable:
            raise ValidationError(_("The return line has no consumable."))
        product = consumable.product_id
        if not product:
            raise ValidationError(_(
                "Consumable '%s' has no linked product."
            ) % consumable.display_name)
        if not product.is_storable:
            raise ValidationError(_(
                "Consumable '%s' must use a product with Track Inventory "
                "enabled."
            ) % consumable.display_name)

        # Reuse the same IT/Consumed location helpers as the Item Handover.
        item_line_model = self.env['it_asset.item.handover.line'].sudo()
        it_location = item_line_model._get_it_location('it_source')
        consumed_location = item_line_model._get_consumed_location(it_location)

        # The Consumed location is virtual, so stock moves from it bypass
        # reservation and would otherwise allow a negative return.  Verify the
        # returned quantity is really available before touching stock.
        quants = self.env['stock.quant'].sudo().search([
            ('product_id', '=', product.id),
            ('location_id', '=', consumed_location.id),
        ])
        available_qty = sum(
            quant.quantity - quant.reserved_quantity for quant in quants
        )
        if float_compare(
            available_qty, self.quantity,
            precision_rounding=product.uom_id.rounding,
        ) < 0:
            raise ValidationError(_(
                "Not enough returned stock available for '%s' in the Consumed "
                "location. Available: %s %s, requested: %s %s."
            ) % (
                product.display_name, available_qty, product.uom_id.name,
                self.quantity, product.uom_id.name,
            ))

        ptype = self.env['stock.picking.type'].sudo().search([
            ('code', '=', 'internal'),
            ('company_id', '=', self.env.company.id),
        ], limit=1)
        if not ptype:
            raise ValidationError(_(
                "Internal Picking Type not found. Please configure a warehouse."
            ))

        origin = '%s - %s' % (self.return_id.name, self.name or _('Consumable'))
        picking = self.env['stock.picking'].sudo().create({
            'picking_type_id': ptype.id,
            'location_id': consumed_location.id,
            'location_dest_id': it_location.id,
            'origin': origin,
            'company_id': self.env.company.id,
        })
        self.env['stock.move'].sudo().create({
            'name': _('Asset Return: %s') % self.return_id.name,
            'product_id': product.id,
            'product_uom_qty': self.quantity,
            'product_uom': product.uom_id.id,
            'picking_id': picking.id,
            'location_id': consumed_location.id,
            'location_dest_id': it_location.id,
        })

        picking.action_confirm()
        picking.action_assign()
        if picking.state == 'assigned':
            remaining = self.quantity
            move_lines = picking.move_line_ids
            if not move_lines:
                picking.action_cancel()
                picking.unlink()
                raise ValidationError(_(
                    "Stock reservation failed. No move line was generated "
                    "for '%s'."
                ) % product.display_name)
            for move_line in move_lines:
                available = move_line.quantity or move_line.product_uom_qty or 0.0
                qty = min(available, remaining)
                move_line.quantity = qty
                move_line.picked = qty > 0
                remaining -= qty
            if float_compare(
                remaining, 0.0,
                precision_rounding=product.uom_id.rounding,
            ) > 0:
                picking.action_cancel()
                picking.unlink()
                raise ValidationError(_(
                    "Not enough returned stock available for '%s'."
                ) % product.display_name)
            picking.button_validate()
            if picking.state != 'done':
                raise ValidationError(_(
                    "The stock return for '%s' could not be completed. "
                    "Please check the Consumed and IT stock locations."
                ) % product.display_name)
        else:
            picking.action_cancel()
            picking.unlink()
            raise ValidationError(_(
                "Not enough returned stock available for '%s'."
            ) % product.display_name)

        _logger.info(
            "Consumable %s returned: %s %s via %s",
            consumable.name, self.quantity, product.uom_id.name,
            self.return_id.name,
        )


class ITAssetHandoverReturn(models.Model):
    _inherit = 'it_asset.handover'

    def action_create_return(self):
        self.ensure_one()
        self._check_asset_officer()
        if self.state != 'signed':
            raise UserError(_("Only signed handovers can be returned."))
        if not self.asset_id or not self.receiver_id:
            raise UserError(_(
                "The handover must have an asset and a receiver."
            ))
        if self.asset_id.state == 'retired':
            raise UserError(_(
                "Asset '%s' is retired and cannot be returned."
            ) % self.asset_id.display_name)
        if self.asset_id.employee_id != self.receiver_id:
            raise UserError(_(
                "Asset '%s' is not assigned to %s."
            ) % (self.asset_id.display_name, self.receiver_id.display_name))

        assignment = self.env['it_asset.assignment'].search([
            ('asset_id', '=', self.asset_id.id),
            ('employee_id', '=', self.receiver_id.id),
            ('state', '=', 'active'),
        ], limit=1)
        if not assignment:
            raise UserError(_(
                "Asset '%s' is no longer actively assigned to %s."
            ) % (self.asset_id.display_name, self.receiver_id.display_name))

        return_model = self.env['it_asset.asset_return']
        return_record = return_model.create({
            'sender_id': self.receiver_id.id,
            'receiver_id': return_model._get_current_employee().id,
            'return_date': fields.Date.context_today(self),
        })

        source = {
            'source_type': 'handover',
            'source_handover_id': self.id,
            'source_reference': self.name,
        }
        return_record._add_asset_line(self.asset_id, source)
        for accessory in self.accessory_ids:
            if not return_record._accessory_already_returned(accessory):
                return_record._add_accessory_line(accessory, self)

        self.sudo().message_post(body=_(
            "Asset Return <b>%s</b> created from this handover."
        ) % return_record.name)
        return return_record.action_open_return()


class ITItemHandoverReturn(models.Model):
    _inherit = 'it_asset.item.handover'

    def action_create_return(self):
        self.ensure_one()
        self._check_asset_officer()
        if self.state != 'signed':
            raise UserError(_("Only signed Item Handovers can be returned."))
        if not self.receiver_id:
            raise UserError(_("The Item Handover must have a receiver."))

        return_model = self.env['it_asset.asset_return']
        returnable_assets = self.env['it_asset.item.handover.line']
        for line in self.line_ids.filtered(
            lambda item: item.item_type == 'asset' and item.asset_id
        ):
            if (line.asset_id.state == 'retired'
                    or line.asset_id.employee_id != self.receiver_id):
                continue
            assignment = self.env['it_asset.assignment'].search([
                ('asset_id', '=', line.asset_id.id),
                ('employee_id', '=', self.receiver_id.id),
                ('state', '=', 'active'),
            ], limit=1)
            if assignment:
                returnable_assets |= line

        returnable_consumables = self.line_ids.filtered(
            lambda item: (
                item.item_type == 'consumable'
                and item.consumable_id
                and item.quantity > 0
                and not return_model._consumable_already_returned(item)
            )
        )

        if not returnable_assets and not returnable_consumables:
            raise UserError(_(
                "There are no returnable assets or consumables on this "
                "Item Handover."
            ))

        return_record = return_model.create({
            'sender_id': self.receiver_id.id,
            'receiver_id': return_model._get_current_employee().id,
            'return_date': fields.Date.context_today(self),
        })

        for line in returnable_assets:
            source = {
                'source_type': 'item_handover',
                'source_item_handover_id': self.id,
                'source_item_handover_line_id': line.id,
                'source_reference': self.name,
            }
            return_record._add_asset_line(line.asset_id, source)

        for line in returnable_consumables:
            return_record._add_consumable_line(line)

        self.sudo().message_post(body=_(
            "Asset Return <b>%s</b> created from this Item Handover."
        ) % return_record.name)
        return return_record.action_open_return()
