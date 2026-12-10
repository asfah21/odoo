from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError


class ITAssetMaterialRequest(models.Model):
    _name = 'it_asset.material_request'
    _description = 'Material Request'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'it_asset.security.mixin']
    _order = 'create_date desc'

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Requester', required=True, default=lambda self: self.env.user.employee_id)
    department_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id', readonly=True)
    request_date = fields.Date(string='Request Date', default=fields.Date.context_today, required=True)
    priority = fields.Selection([
        ('p1', 'P1'),
        ('p2', 'P2'),
        ('p3', 'P3'),
    ], string='Priority', default='p2')
    reason = fields.Text(string='Reason')
    notes = fields.Text(string='Notes')
    checked_by_id = fields.Many2one('hr.employee', string='Diperiksa Oleh')
    verified_by_id = fields.Many2one('hr.employee', string='Diverifikasi Oleh')
    known_by_id = fields.Many2one('hr.employee', string='Diketahui Oleh')
    approved_by_id = fields.Many2one('hr.employee', string='Disetujui Oleh')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('partially_fulfilled', 'Partially Fulfilled'),
        ('fulfilled', 'Fulfilled'),
        ('rejected', 'Rejected')
    ], string='Status', default='draft', tracking=True)

    line_ids = fields.One2many('it_asset.material_request.line', 'request_id', string='Items')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not self.env.su and not self._is_asset_officer():
                if vals.get('state') not in (None, False, 'draft'):
                    raise AccessError(_(
                        "Only IT Asset Officers can create a request in this state."
                    ))
                if any(vals.get(field) for field in (
                    'checked_by_id', 'verified_by_id', 'known_by_id',
                    'approved_by_id',
                )):
                    raise AccessError(_(
                        "Only IT Asset Officers can set approval fields."
                    ))
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('it_asset.material_request') or _('New')
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su and not self._is_asset_officer():
            if 'employee_id' in vals:
                for record in self:
                    if vals.get('employee_id') != record.employee_id.id:
                        raise AccessError(_(
                            "Only IT Asset Officers can change the requester."
                        ))
            if any(vals.get(field) for field in (
                'checked_by_id', 'verified_by_id', 'known_by_id',
                'approved_by_id',
            )):
                raise AccessError(_(
                    "Only IT Asset Officers can set approval fields."
                ))
            if 'state' in vals:
                for record in self:
                    if vals.get('state') == record.state:
                        continue
                    if not (
                        record.state == 'draft'
                        and vals.get('state') == 'submitted'
                        and record.employee_id.user_id == self.env.user
                    ):
                        raise AccessError(_(
                            "Only IT Asset Officers can change the request status."
                        ))
        return super().write(vals)

    def action_submit(self):
        for record in self:
            if record.state != 'draft':
                raise UserError(_("Only draft requests can be submitted."))
        self.write({'state': 'submitted'})

    def action_approve(self):
        self._check_asset_officer()
        for record in self:
            if record.state != 'submitted':
                raise UserError(_("Only submitted requests can be approved."))
        self.write({'state': 'approved'})

    def action_reject(self):
        self._check_asset_officer()
        for record in self:
            if record.state not in ('submitted', 'approved'):
                raise UserError(_("Only submitted or approved requests can be rejected."))
        self.write({'state': 'rejected'})

    def action_fulfill(self):
        self.ensure_one()
        self._check_asset_officer()
        if self.state not in ('approved', 'partially_fulfilled'):
            raise UserError(_(
                "Only approved or partially fulfilled requests can be fulfilled."
            ))
        wizard_lines = []
        for line in self.line_ids:
            remaining = max(0.0, line.quantity - line.qty_fulfilled)
            if remaining > 0:
                wizard_lines.append((0, 0, {
                    'line_id': line.id,
                    'name': line.name,
                    'uom': line.uom,
                    'qty_requested': line.quantity,
                    'qty_previously_fulfilled': line.qty_fulfilled,
                    'qty_remaining': remaining,
                    'qty_to_fulfill': remaining,
                }))
        if not wizard_lines:
            raise UserError(_("All items in this request have already been fulfilled."))

        wizard = self.env['it_asset.material_request.fulfill.wizard'].create({
            'request_id': self.id,
            'line_ids': wizard_lines,
        })
        return {
            'name': _('Fulfill Material Request'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.material_request.fulfill.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _check_fulfillment_status(self):
        for rec in self:
            if rec.state not in ('approved', 'partially_fulfilled', 'fulfilled'):
                continue
            if not rec.line_ids:
                continue
            total_qty = sum(rec.line_ids.mapped('quantity'))
            total_fulfilled = sum(rec.line_ids.mapped('qty_fulfilled'))
            if total_fulfilled >= total_qty and total_qty > 0:
                rec.write({'state': 'fulfilled'})
            elif total_fulfilled > 0:
                rec.write({'state': 'partially_fulfilled'})
            elif rec.state in ('partially_fulfilled', 'fulfilled'):
                rec.write({'state': 'approved'})

    def export_material_request_excel(self):
        """Export Excel untuk Material Request"""
        return self.env['it_asset.excel_template'].export_material_request_excel(self.id)


class ITAssetMaterialRequestLine(models.Model):
    _name = 'it_asset.material_request.line'
    _description = 'Material Request Line'
    _order = 'id asc'

    request_id = fields.Many2one('it_asset.material_request', string='Request', required=True, ondelete='cascade')
    name = fields.Char(string='Item Name', required=True)
    description = fields.Char(string='Description')
    quantity = fields.Float(string='Requested Qty', default=1.0, required=True)
    qty_fulfilled = fields.Float(string='Fulfilled Qty', default=0.0, copy=False)
    qty_remaining = fields.Float(string='Remaining Qty', compute='_compute_qty_fulfillment', store=True)
    fulfillment_status = fields.Selection([
        ('pending', 'Pending'),
        ('partial', 'Partial'),
        ('fulfilled', 'Fulfilled'),
    ], string='Status', compute='_compute_qty_fulfillment', store=True)
    uom = fields.Char(string='Unit of Measure', default='Unit')    
    purpose = fields.Char(string='Untuk Kebutuhan')
    reason = fields.Char(string='Keterangan')
    notes = fields.Text(string='Notes')

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su and not self.env.user.has_group(
            'it_asset.group_it_asset_officer'
        ):
            for vals in vals_list:
                if vals.get('qty_fulfilled') not in (None, 0, 0.0, False):
                    raise AccessError(_(
                        "Only IT Asset Officers can set fulfilled quantities."
                    ))
                if vals.get('fulfillment_status') not in (
                    None, False, 'pending',
                ):
                    raise AccessError(_(
                        "Only IT Asset Officers can change fulfillment fields."
                    ))
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su and not self.env.user.has_group(
            'it_asset.group_it_asset_officer'
        ):
            if 'request_id' in vals:
                for record in self:
                    if vals.get('request_id') != record.request_id.id:
                        raise AccessError(_(
                            "Only IT Asset Officers can move a line to "
                            "another request."
                        ))
            for field in (
                'qty_fulfilled', 'qty_remaining', 'fulfillment_status',
            ):
                if field in vals:
                    for record in self:
                        if vals[field] != record[field]:
                            raise AccessError(_(
                                "Only IT Asset Officers can change "
                                "fulfillment fields."
                            ))
        return super().write(vals)

    @api.depends('quantity', 'qty_fulfilled')
    def _compute_qty_fulfillment(self):
        for line in self:
            remaining = max(0.0, line.quantity - line.qty_fulfilled)
            line.qty_remaining = remaining
            if line.qty_fulfilled <= 0:
                line.fulfillment_status = 'pending'
            elif line.qty_fulfilled < line.quantity:
                line.fulfillment_status = 'partial'
            else:
                line.fulfillment_status = 'fulfilled'
