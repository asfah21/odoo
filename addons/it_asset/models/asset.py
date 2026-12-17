from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare
from dateutil.relativedelta import relativedelta
import logging

_logger = logging.getLogger(__name__)

class ITAsset(models.Model):
    _name = 'it_asset.asset'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'IT Asset'
    _order = 'id desc'
    _rec_name = 'asset_display_name'
    _rec_names_search = ['name', 'asset_tag', 'lot_id.name']

    asset_type = fields.Selection([
        ('it', 'IT'),
        ('operation', 'Operation'),
    ], string='Owner', default='it', required=True, tracking=True)
    it_type = fields.Selection([
        ('asset', 'Asset'),
        ('accessory', 'Accessory'),
        ('spare_part', 'Spare Part'),
        ('tool', 'Tool'),
        ('consumable', 'Consumable'),
    ], string='Type', default='asset', tracking=True)

    name = fields.Char(string='Asset Name', required=True, tracking=True)
    model = fields.Char(string='Model', tracking=True)
    specification = fields.Text(string='Specification')
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict', tracking=True)
    asset_tag = fields.Char(string='Asset Tag', tracking=True, copy=False)
    category_id = fields.Many2one('it_asset.category', string='Category', tracking=True)
    is_consumable = fields.Boolean(related='category_id.is_consumable', store=True)
    lot_id = fields.Many2one('stock.lot', string='Serial Number', tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Assigned To (User)', tracking=True)
    unit_id = fields.Many2one('it_asset.unit', string='Assigned Unit', tracking=True, help="Reference to Excavator, Dump Truck, etc.")
    
    state = fields.Selection([
        ('available', 'Available'),
        ('in_use', 'In Use'),
        ('maintenance', 'Out of Service'),
        ('retired', 'Retired'),
    ], string='Status', default='available', tracking=True)
    
    condition = fields.Selection([
        ('good', 'Good'),
        ('degraded', 'Degraded'),
        ('broken', 'Broken'),
    ], string='Condition', default='good', tracking=True)

    usage_type = fields.Selection([
        ('personal', 'Personal (User)'),
        ('unit', 'Unit (Operation)'),
        ('shared', 'Shared'),
    ], string='Usage Type', default='personal', required=True, tracking=True)

    room = fields.Char(string='Home Location / Room', tracking=True, help="Standby location for shared assets (e.g. Pool Kendaraan Depan, Meeting Room Lt. 2)")

    radio_mode = fields.Selection([
        ('analog', 'Analog'),
        ('digital', 'Digital'),
        ('dual', 'Dual Mode'),
    ], string='Radio Mode', tracking=True)

    is_stock_synced = fields.Boolean(string='Stock Synced', default=False, readonly=True, tracking=False)
    assignment_ids = fields.One2many('it_asset.assignment', 'asset_id', string='Assignments')
    swap_ids = fields.One2many('it_asset.swap', 'asset_id', string='Swap History')
    maintenance_ids = fields.One2many('it_asset.maintenance', 'asset_id', string='Maintenances')
    printer_usage_ids = fields.One2many('it_asset.printer.usage', 'asset_id', string='Printer Usage Records')
    is_printer = fields.Boolean(compute='_compute_is_printer', store=True)
    damage_report_count = fields.Integer(compute='_compute_form_counts')
    handover_count = fields.Integer(compute='_compute_form_counts')
    assignment_count = fields.Integer(string='History Count', compute='_compute_form_counts')
    asset_display_name = fields.Char(string='Display Name', compute='_compute_asset_display_name', store=True)

    def _compute_form_counts(self):
        # New records carry a NewId; querying with it would produce an
        # invalid SQL domain.  They simply have no related history yet.
        asset_ids = self.filtered(lambda record: record._origin).ids
        if asset_ids:
            damage_counts = {
                asset.id: count
                for asset, count in self.env['it_asset.damage_report']._read_group(
                    [('asset_id', 'in', asset_ids)], ['asset_id'], ['__count'])
            }
            handover_counts = {
                asset.id: count
                for asset, count in self.env['it_asset.handover']._read_group(
                    [('asset_id', 'in', asset_ids)], ['asset_id'], ['__count'])
            }
            assignment_counts = {
                asset.id: count
                for asset, count in self.env['it_asset.assignment']._read_group(
                    [('asset_id', 'in', asset_ids)], ['asset_id'], ['__count'])
            }
        else:
            damage_counts = {}
            handover_counts = {}
            assignment_counts = {}
        for record in self:
            record.damage_report_count = damage_counts.get(record.id, 0)
            record.handover_count = handover_counts.get(record.id, 0)
            record.assignment_count = assignment_counts.get(record.id, 0)

    def action_view_damage_reports(self):
        return {
            'name': _('Damage Reports'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.damage_report',
            'view_mode': 'list,form',
            'domain': [('asset_id', '=', self.id)],
            'context': {'default_asset_id': self.id},
        }

    def action_view_handovers(self):
        return {
            'name': _('Handovers'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.handover',
            'view_mode': 'list,form',
            'domain': [('asset_id', '=', self.id)],
            'context': {'default_asset_id': self.id},
        }

    def action_view_assignments(self):
        return {
            'name': _('History'),
            'type': 'ir.actions.act_window',
            'res_model': 'it_asset.assignment',
            'view_mode': 'list,form',
            'domain': [('asset_id', '=', self.id)],
            'context': {'default_asset_id': self.id, 'search_default_asset_id': self.id},
        }

    _sql_constraints = [
        ('unique_lot_id', 'unique(lot_id)', 'Serial number must be unique!'),
        ('unique_asset_tag', 'unique(asset_tag)', 'Asset Tag must be unique!')
    ]

    @api.depends('category_id', 'category_id.name')
    def _compute_is_printer(self):
        for record in self:
            category_name = (record.category_id.name or '').lower()
            record.is_printer = 'printer' in category_name

    @api.depends('name', 'asset_tag', 'lot_id')
    def _compute_asset_display_name(self):
        for record in self:
            parts = []
            if record.asset_tag:
                parts.append(str(record.asset_tag))
            parts.append(str(record.name) if record.name else '/')
            if record.lot_id:
                parts.append(str(record.lot_id.name))
            record.asset_display_name = ' - '.join(parts)

    def name_get(self):
        result = []
        for record in self:
            parts = []
            if record.asset_tag:
                parts.append(str(record.asset_tag))
            parts.append(str(record.name) if record.name else '/')
            if record.lot_id:
                parts.append(str(record.lot_id.name))
            display_name = ' - '.join(parts)
            result.append((record.id, display_name))
        return result

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        domain = list(args)
        if name:
            # Search by name, asset_tag, or serial number (lot_id.name).
            # Keep the caller domain (e.g. unit asset_ids filters) instead of
            # replacing it; otherwise a many2one search can select an asset
            # outside the intended domain.
            name_domain = [
                '|', '|',
                ('name', operator, name),
                ('asset_tag', operator, name),
                ('lot_id.name', operator, name),
            ]
            domain = name_domain + domain
        # Pass empty name to super() so it doesn't add duplicate name search,
        # since we already included name in our domain above
        return super(ITAsset, self).name_search(name='', args=domain, operator=operator, limit=limit)

    @api.onchange('usage_type')
    def _onchange_usage_type(self):
        if self.usage_type == 'shared':
            self.employee_id = False
            self.unit_id = False
        elif self.usage_type == 'personal':
            self.unit_id = False
            self.room = False
        elif self.usage_type == 'unit':
            self.employee_id = False
            self.room = False

    @api.onchange('employee_id', 'unit_id')
    def _onchange_assignment(self):
        """Immediate UI feedback for state change"""
        if self.employee_id or self.unit_id:
            if self.state == 'available':
                self.state = 'in_use'
        elif not self.employee_id and not self.unit_id:
            if self.state == 'in_use':
                self.state = 'available'

    # --- REFACTORED CORE LOGIC ---

    @api.model_create_multi
    def create(self, vals_list):
        # Check the ACL before any stock probing so a read-only user cannot
        # use the preflight error messages to inspect IT stock.
        self.check_access('create')
        skip_sync = bool(
            self.env.context.get('skip_stock_move') and self.env.su
        )
        for vals in vals_list:
            # An asset has a single owner type.  The form already clears the
            # other owner through usage_type onchange; enforce the same rule
            # for direct RPC writes.
            if vals.get('employee_id'):
                vals['unit_id'] = False
            elif vals.get('unit_id'):
                vals['employee_id'] = False
            product = self.env['product.product']
            if vals.get('product_id'):
                product = self.env['product.product'].browse(vals['product_id'])
            stockable = bool(product and product.is_storable)
            if vals.get('employee_id') or vals.get('unit_id'):
                vals['state'] = 'in_use'
                vals['is_stock_synced'] = stockable

            # Pre-flight check (No manual locking).  In Odoo 18 physical
            # products are type 'consu' with is_storable=True; type values
            # 'product'/'storable' no longer exist.
            if stockable and vals.get('state', 'available') not in (
                'retired', 'maintenance',
            ):
                self._preflight_stock_check(product, vals.get('lot_id'))

        records = super(ITAsset, self).create(vals_list)

        if not skip_sync:
            for record in records:
                if record.employee_id:
                    if record._is_stockable():
                        record._trigger_stock_assignment(record.employee_id)
                    record._create_handover_log(record.employee_id.id)
                elif record.unit_id:
                    if record._is_stockable():
                        record._trigger_stock_assignment(record.unit_id)
        
        return records

    def write(self, vals):
        # Check access before preflight/stock operations.  Odoo would check
        # this inside super().write(), but by then the preflight would already
        # have revealed whether a product/lot exists in IT stock.
        self.check_access('write')
        skip_sync = bool(
            self.env.context.get('skip_stock_move') and self.env.su
        )
        bypass_damage = bool(
            self.env.context.get('from_damage_report') and self.env.su
        )

        # 1. Enforce Retired Read-Only Policy
        if any(r.state == 'retired' for r in self) and 'state' not in vals:
             raise UserError(_("Retired assets are read-only. Reactivate the asset to make changes."))

        # 2. Prevent manual selection of 'maintenance' (Out of Service) and 'broken'
        #    These can only be set automatically via Damage Report confirmation.
        #    The internal damage-report flow runs with sudo() and sets
        #    'from_damage_report', so a regular RPC caller cannot forge it.
        if not bypass_damage:
            if vals.get('state') == 'maintenance':
                raise UserError(_("Status 'Out of Service' cannot be selected manually. It is automatically set via Damage Report."))
            if vals.get('condition') == 'broken':
                raise UserError(_("Condition 'Broken' cannot be selected manually. It is automatically set via Damage Report."))

        # 3. Logic: Broken -> Maintenance
        if vals.get('condition') == 'broken':
            vals['state'] = 'maintenance'

        # 4. Usage Type Logic.  Keep the two owner types mutually exclusive
        # even when the write comes from RPC rather than the form onchange.
        if vals.get('employee_id'):
            vals['unit_id'] = False
        elif vals.get('unit_id'):
            vals['employee_id'] = False
        if 'employee_id' in vals or 'unit_id' in vals:
            if vals.get('employee_id') or vals.get('unit_id'):
                vals['state'] = 'in_use'
                if not skip_sync:
                    vals['is_stock_synced'] = True
            else:
                 vals['state'] = 'available'
                 vals['is_stock_synced'] = False

        # Capture the previous owner before writing.  The asset can have an
        # employee owner, a unit owner, or both, and switching between them is
        # not a stock movement when the asset is already in service.
        old_data = {
            record.id: {
                'emp': record.employee_id.id,
                'unit': record.unit_id.id,
            }
            for record in self
        }

        if not skip_sync:
            # Preflight only when the asset really enters service from IT
            # stock, or when its product/lot is changed.  A reassignment
            # between two owners must not require the asset to be in IT stock.
            for record in self:
                old_emp_id = old_data[record.id]['emp']
                old_unit_id = old_data[record.id]['unit']
                old_owner = bool(old_emp_id or old_unit_id)
                want_emp_id = vals.get('employee_id', old_emp_id)
                want_unit_id = vals.get('unit_id', old_unit_id)
                assigning_from_stock = (
                    bool(want_emp_id or want_unit_id) and not old_owner
                )
                if not (
                    'product_id' in vals
                    or 'lot_id' in vals
                    or assigning_from_stock
                ):
                    continue

                p_id = vals.get('product_id', record.product_id.id)
                l_id = vals.get('lot_id', record.lot_id.id)
                st = vals.get('state', record.state)
                product = self.env['product.product'].browse(p_id)
                if (
                    product.is_storable
                    and st not in ['retired', 'maintenance']
                ):
                    self._preflight_stock_check(product, l_id)

        res = super(ITAsset, self).write(vals)

        # Normalize state/is_stock_synced against the effective owner.  This
        # matters when the client sends only the field it cleared (for example
        # unit_id=False on an employee-owned asset) and the other owner is not
        # present in vals.
        if 'employee_id' in vals or 'unit_id' in vals:
            for record in self:
                if record.state not in ('available', 'in_use'):
                    continue
                has_owner = bool(record.employee_id or record.unit_id)
                desired_state = 'in_use' if has_owner else 'available'
                if skip_sync:
                    # Handover flows manage their own stock documents and
                    # update is_stock_synced after the transfer succeeds.
                    desired_sync = record.is_stock_synced
                else:
                    desired_sync = has_owner and record._is_stockable()
                if (
                    record.state != desired_state
                    or record.is_stock_synced != desired_sync
                ):
                    self.env.cr.execute(
                        "UPDATE it_asset_asset "
                        "SET state = %s, is_stock_synced = %s WHERE id = %s",
                        (desired_state, desired_sync, record.id),
                    )
                    record.invalidate_recordset(['state', 'is_stock_synced'])

        # Connect with Handover and Assignment History.
        # Handover/item-handover flows set skip_stock_move because they manage
        # their own assignment and stock documents explicitly.
        if not skip_sync and ('employee_id' in vals or 'unit_id' in vals):
            for record in self:
                old_emp_id = old_data[record.id]['emp']
                old_unit_id = old_data[record.id]['unit']
                new_emp_id = vals.get('employee_id', record.employee_id.id)
                new_unit_id = vals.get('unit_id', record.unit_id.id)
                old_owner = bool(old_emp_id or old_unit_id)
                new_owner = bool(new_emp_id or new_unit_id)

                # A new employee owner always gets a fresh handover and
                # assignment.  When the employee owner is cleared, close the
                # old assignment without creating a duplicate one.
                if new_emp_id and new_emp_id != old_emp_id:
                    record._create_handover_log(new_emp_id)
                elif old_emp_id and not new_emp_id:
                    record._close_active_assignments()

                if not old_owner and new_owner:
                    if record._is_stockable():
                        target = (
                            record.employee_id if new_emp_id
                            else record.unit_id
                        )
                        record._trigger_stock_assignment(target)
                elif old_owner and not new_owner:
                    if record._is_stockable():
                        old_target = (
                            self.env['hr.employee'].browse(old_emp_id)
                            if old_emp_id
                            else self.env['it_asset.unit'].browse(old_unit_id)
                        )
                        record._trigger_stock_return(old_target)
                    self.env.cr.execute(
                        "UPDATE it_asset_asset SET is_stock_synced = FALSE WHERE id = %s",
                        (record.id,),
                    )
                    record.invalidate_recordset(['is_stock_synced'])
        return res

    def _close_active_assignments(self, return_date=None):
        """Close every active assignment before recording a new owner."""
        self.ensure_one()
        assignments = self.env['it_asset.assignment'].search([
            ('asset_id', '=', self.id),
            ('state', '=', 'active'),
        ])
        if assignments:
            assignments.write({
                'return_date': return_date or fields.Date.context_today(self),
                'state': 'returned',
            })

    def _create_handover_log(self, emp_id):
        self.ensure_one()
        employee = self.env['hr.employee'].browse(emp_id)
        if not employee:
            return

        # Never leave more than one active assignment for an asset.
        self._close_active_assignments()

        # 1. Create Handover (BAST)
        # Search for current user's employee record
        sender = self.env.user.employee_id or self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        if sender:
            try:
                self.env['it_asset.handover'].create({
                    'asset_id': self.id,
                    'sender_id': sender.id,
                    'receiver_id': employee.id,
                    'handover_date': fields.Date.context_today(self),
                    'state': 'draft',
                })
            except Exception as e:
                _logger.warning("Failed to create handover record: %s", str(e))
        else:
            _logger.info("Skipping handover creation: current user has no employee record.")

        # 2. Create Assignment History
        self.env['it_asset.assignment'].create({
            'asset_id': self.id,
            'employee_id': employee.id,
            'assignment_date': fields.Date.context_today(self),
            'state': 'active',
        })

    # --- INTERNAL ENGINE ---

    def _is_stockable(self):
        """True for Odoo 18 goods with Track Inventory enabled."""
        self.ensure_one()
        return bool(self.product_id and self.product_id.is_storable)

    def _preflight_stock_check(self, product, lot_id=None):
        """Friendly Pre-flight check before tech-op"""
        it_loc = self._get_it_location('it_source')
        domain = [('product_id', '=', product.id), ('location_id', 'child_of', it_loc.id)]
        if lot_id:
            domain.append(('lot_id', '=', lot_id.id if hasattr(lot_id, 'id') else lot_id))
            
        quants = self.env['stock.quant'].sudo().search(domain)
        if not quants:
            raise ValidationError(_("STOCK ERROR: Product/SN not found in IT Stock."))
        
        # Check Free Qty (Quantity - Reserved)
        free_qty = sum(quants.mapped(lambda q: q.quantity - q.reserved_quantity))
        if free_qty <= 0:
            raise ValidationError(_("STOCK UNAVAILABLE: Product exists but is already RESERVED for another operation."))

    def _get_it_location(self, type):
        param_key = f"it_asset.{type}_location_id"
        loc_id = self.env['ir.config_parameter'].sudo().get_param(param_key)
        
        if loc_id:
            loc = self.env['stock.location'].sudo().browse(int(loc_id))
            if loc.exists(): return loc

        stock_location = self.env['stock.location'].sudo()
        wh = self.env['stock.warehouse'].sudo().search(
            [('company_id', '=', self.env.company.id)], limit=1
        )
        if not wh:
            wh = self.env['stock.warehouse'].sudo().search([], limit=1)
        if not wh:
            raise UserError(_("Setup Warehouse first."))

        if type == 'it_source':
            loc = stock_location.search([
                ('name', '=', 'IT'),
                ('location_id', '=', wh.lot_stock_id.id),
            ], limit=1)
            if not loc:
                loc = stock_location.create({
                    'name': 'IT', 'location_id': wh.lot_stock_id.id,
                    'usage': 'internal', 'company_id': self.env.company.id,
                })
        else:
            parent = self._get_it_location('it_source')
            loc = stock_location.search([
                ('name', '=', 'User'),
                ('location_id', '=', parent.id),
            ], limit=1)
            if not loc:
                loc = stock_location.create({
                    'name': 'User', 'location_id': parent.id,
                    'usage': 'internal', 'company_id': self.env.company.id,
                })
        
        self.env['ir.config_parameter'].sudo().set_param(param_key, loc.id)
        return loc

    def _reconcile_serial_stock_position(self, lot, src, dest):
        """Decide whether a serial asset needs the src -> dest move.

        Serial-tracked assets are unique physical units, so the actual quant
        location is the source of truth rather than ``is_stock_synced`` or the
        owner fields.  If the serial is not in the source location but already
        sits in the destination subtree, skip the move instead of failing.
        """
        self.ensure_one()
        product = self.product_id
        Quant = self.env['stock.quant'].sudo()
        rounding = product.uom_id.rounding

        src_quants = Quant.search([
            ('product_id', '=', product.id),
            ('lot_id', '=', lot.id),
            ('location_id', '=', src.id),
        ])
        src_qty = sum(src_quants.mapped('quantity'))
        src_available = Quant._get_available_quantity(
            product, src, lot_id=lot, strict=True,
        )
        if float_compare(src_available, 1.0, precision_rounding=rounding) >= 0:
            return 'move'

        if float_compare(src_qty, 0.0, precision_rounding=rounding) > 0:
            raise UserError(_(
                "STOCK RESERVATION FAILED: Serial %(lot)s for %(product)s "
                "is present in %(location)s but fully reserved by another "
                "operation. Selesaikan atau batalkan transaksi yang "
                "mereservasi serial tersebut terlebih dahulu."
            ) % {
                'lot': lot.name,
                'product': product.display_name,
                'location': src.display_name,
            })

        all_quants = Quant.search([
            ('product_id', '=', product.id),
            ('lot_id', '=', lot.id),
            ('quantity', '>', 0),
        ])
        all_total = sum(all_quants.mapped('quantity'))
        all_locations = ', '.join(sorted(set(
            '%s (%g)' % (quant.location_id.display_name, quant.quantity)
            for quant in all_quants
        ))) or _('tidak ditemukan di stok internal')

        dest_quants = all_quants.filtered(
            lambda quant: quant.location_id._child_of(dest)
        )
        dest_total = sum(dest_quants.mapped('quantity'))
        if float_compare(all_total, 1.0, precision_rounding=rounding) > 0:
            raise UserError(_(
                "Stok serial %(lot)s untuk %(product)s tidak konsisten: "
                "ditemukan duplikat/quant berlebih (%(detail)s). Tujuan "
                "transfer: %(location)s. Pastikan hanya ada 1 unit di "
                "lokasi yang benar sebelum memproses transfer."
            ) % {
                'lot': lot.name,
                'product': product.display_name,
                'location': dest.display_name,
                'detail': all_locations,
            })

        if float_compare(dest_total, 1.0, precision_rounding=rounding) == 0:
            _logger.info(
                "Serial %s for asset %s already in destination %s (%s); "
                "skipping stock move %s -> %s.",
                lot.name, self.name, dest.display_name, all_locations,
                src.display_name, dest.display_name,
            )
            return 'already_there'

        raise UserError(_(
            "STOCK RESERVATION FAILED: Serial %(lot)s for %(product)s "
            "is not available in %(location)s and is not present in "
            "%(destination)s. Lokasi stok saat ini: %(detail)s."
        ) % {
            'lot': lot.name,
            'product': product.display_name,
            'location': src.display_name,
            'destination': dest.display_name,
            'detail': all_locations,
        })

    def _check_lot_move_consistency(self, lot, src, dest):
        """Validate stock consistency before moving an asset's lot/serial.

        Serial-tracked products may only have one unit across a location tree.
        Odoo only detects duplicates after the transfer is validated, raising a
        technical "serial number has already been assigned" error.  Check it up
        front so the operator gets an actionable message instead.
        """
        self.ensure_one()
        product = self.product_id
        Quant = self.env['stock.quant'].sudo()
        rounding = product.uom_id.rounding

        available = Quant._get_available_quantity(
            product, src, lot_id=lot, strict=True,
        )
        if float_compare(available, 1.0, precision_rounding=rounding) < 0:
            raise UserError(_(
                "STOCK RESERVATION FAILED: Serial/lot %(lot)s for %(product)s "
                "is not available in %(location)s."
            ) % {
                'lot': lot.name,
                'product': product.display_name,
                'location': src.display_name,
            })

        if product.tracking != 'serial':
            return

        all_positive = Quant.search([
            ('product_id', '=', product.id),
            ('lot_id', '=', lot.id),
            ('quantity', '>', 0),
        ])
        all_positive_total = sum(all_positive.mapped('quantity'))
        if float_compare(all_positive_total, 1.0, precision_rounding=rounding) > 0:
            detail = ', '.join(sorted(set(
                '%s (%g)' % (quant.location_id.display_name, quant.quantity)
                for quant in all_positive
            )))
            raise UserError(_(
                "Stok serial %(lot)s untuk %(product)s tidak konsisten: "
                "ditemukan duplikat/quant berlebih (%(detail)s). Pastikan "
                "hanya ada 1 unit di lokasi yang benar sebelum memproses "
                "transfer."
            ) % {
                'lot': lot.name,
                'product': product.display_name,
                'detail': detail or '-',
            })

        dest_quants = Quant.search([
            ('product_id', '=', product.id),
            ('lot_id', '=', lot.id),
            ('location_id', 'child_of', dest.id),
            ('quantity', '!=', 0),
        ])
        dest_total = sum(dest_quants.mapped('quantity'))
        # When the source is already inside the destination subtree (e.g.
        # User -> IT), the move does not change that subtree's total.
        # Otherwise it adds one unit to the destination subtree.
        if not src._child_of(dest):
            dest_total += 1.0
        if float_compare(abs(dest_total), 1.0, precision_rounding=rounding) > 0:
            detail = ', '.join(sorted(set(
                '%s (%g)' % (quant.location_id.display_name, quant.quantity)
                for quant in dest_quants
            )))
            raise UserError(_(
                "Stok serial %(lot)s untuk %(product)s tidak konsisten: "
                "ditemukan duplikat/quant berlebih di lokasi tujuan "
                "%(location)s (%(detail)s). Pastikan hanya ada 1 unit di "
                "lokasi yang benar sebelum memproses transfer."
            ) % {
                'lot': lot.name,
                'product': product.display_name,
                'location': dest.display_name,
                'detail': detail or '-',
            })

    def _create_it_stock_move(self, src, dest, reference):
        """Standard Odoo 18 Internal Transfer Logic with proper error handling."""
        self.ensure_one()
        product = self.product_id
        lot = self.lot_id
        rounding = product.uom_id.rounding

        if lot:
            if (
                product.tracking == 'serial'
                and self._reconcile_serial_stock_position(lot, src, dest)
                    == 'already_there'
            ):
                return False
            self._check_lot_move_consistency(lot, src, dest)

        ptype = self.env['stock.picking.type'].sudo().search([
            ('code', '=', 'internal'),
            ('company_id', '=', self.env.company.id),
        ], limit=1)
        if not ptype:
            raise UserError(_("Internal Picking Type missing."))
        
        picking = self.env['stock.picking'].sudo().create({
            'picking_type_id': ptype.id,
            'location_id': src.id,
            'location_dest_id': dest.id,
            'origin': self.name,
            'company_id': self.env.company.id,
        })
        
        move = self.env['stock.move'].sudo().create({
            'name': reference, 'product_id': product.id,
            'product_uom_qty': 1.0, 'product_uom': product.uom_id.id,
            'picking_id': picking.id, 'location_id': src.id, 'location_dest_id': dest.id,
        })
        
        picking.action_confirm()

        if lot:
            # The source location (IT/User) is shared by every asset of the
            # same product, so a generic action_assign() may reserve another
            # serial.  Drop that reservation and reserve this asset's lot.
            if move.move_line_ids:
                move._do_unreserve()
            taken = move._update_reserved_quantity(
                1.0, src, lot_id=lot, strict=True,
            )
            move_lines = move.move_line_ids
            if (float_compare(taken, 1.0, precision_rounding=rounding) < 0
                    or not move_lines):
                picking.action_cancel()
                picking.unlink()
                raise UserError(_(
                    "STOCK RESERVATION FAILED: Serial/lot %(lot)s for "
                    "%(product)s could not be reserved in %(location)s. "
                    "Perhaps it was just taken by another user."
                ) % {
                    'lot': lot.name,
                    'product': product.display_name,
                    'location': src.display_name,
                })
            # An asset is one physical unit: keep a single picked line with
            # the exact lot of this asset.
            move_lines.write({'quantity': 1.0, 'picked': True})
            move._recompute_state()
        else:
            picking.action_assign()

        # HERE IS THE REAL ATOMICITY (Relying on Odoo internal engine)
        if picking.state == 'assigned':
            move_lines = picking.move_line_ids
            if not move_lines:
                picking.action_cancel()
                picking.unlink()
                raise UserError(_("STOCK RESERVATION FAILED: No move line was generated."))
            if not lot:
                # An asset is one physical unit. Put the unit on the first
                # reservation line and clear any extra quant lines to avoid
                # consuming more than one unit.
                for index, line in enumerate(move_lines):
                    line.quantity = 1.0 if index == 0 else 0.0
                    line.picked = index == 0
            picking.button_validate()
        else:
            # Clean exit for failures
            picking.action_cancel()
            picking.unlink()
            raise UserError(_("STOCK RESERVATION FAILED: The item at %s could not be reserved. Perhaps it was just taken by another user.") % src.display_name)
        return True

    def _trigger_stock_assignment(self, target):
        return self._create_it_stock_move(
            self._get_it_location('it_source'),
            self._get_it_location('it_user'),
            _("Assigned: %s") % target.name,
        )

    def _trigger_stock_return(self, target):
        return self._create_it_stock_move(
            self._get_it_location('it_user'),
            self._get_it_location('it_source'),
            _("Return: %s") % target.name,
        )

    def _ensure_stock_assignment_sync(self, had_owner):
        """Keep stock and is_stock_synced aligned after a handover write.

        Normal first assignments move IT -> User.  For lot/serial assets that
        already have an owner record, reconcile legacy states where physical
        stock never left IT (or already sits in User) using the actual quant.
        """
        self.ensure_one()
        if not self._is_stockable():
            return
        needs_assignment = not had_owner
        if not needs_assignment and self.lot_id:
            needs_assignment = not self._has_lot_quantity_in_location(
                self._get_it_location('it_user')
            )
        if needs_assignment:
            target = self.employee_id or self.unit_id
            if target:
                self._trigger_stock_assignment(target)
        if not had_owner or self.lot_id:
            self.with_context(skip_stock_move=True).write({
                'is_stock_synced': True,
            })

    def _has_lot_quantity_in_location(self, location):
        """Return whether this asset's lot currently has stock in location."""
        self.ensure_one()
        if not self.lot_id:
            return False
        quants = self.env['stock.quant'].sudo().search([
            ('product_id', '=', self.product_id.id),
            ('lot_id', '=', self.lot_id.id),
            ('location_id', '=', location.id),
            ('quantity', '>', 0),
        ])
        return bool(quants)

    # --- DASHBOARD (Optimized _read_group) ---

    @api.model
    def get_dashboard_stats(self, date_start=None, date_end=None, category_ids=None, fleet_category_ids=None, comp_asset_cat_ids=None, printer_period='7D', radio_mode='digital'):
        """Fetch all dashboard statistics in one call"""
        # Convert JS null/string 'null' to Python None
        if not printer_period: printer_period = '7D'
        if date_start == 'null' or not date_start: date_start = None
        if date_end == 'null' or not date_end: date_end = None
        
        domain = []
        if category_ids:
            domain.append(('category_id', 'in', category_ids))
        if date_start: domain.append(('create_date', '>=', date_start))
        if date_end: domain.append(('create_date', '<=', date_end))

        # Stats domain for Operation (Radios) restricted to Radio Rig
        op_domain = domain + [('asset_type', '=', 'operation'), ('category_id.name', '=', 'Radio Rig')]
        if radio_mode and radio_mode != 'all':
            op_domain.append(('radio_mode', '=', radio_mode))

        # Basic Stats
        stats = {
            'total_assets': self.search_count(domain),
            'total_it': self.search_count(domain + [('asset_type', '=', 'it')]),
            'total_operation': self.search_count(op_domain),
            'available': self.search_count(domain + [('asset_type', '=', 'it'), ('state', '=', 'available')]),
            'assigned': self.search_count(domain + [('asset_type', '=', 'it'), ('state', '=', 'in_use')]),
            'unavailable_broken': self.search_count(domain + [('asset_type', '=', 'it'), ('state', '=', 'maintenance')]),
            'retired': self.search_count(domain + [('asset_type', '=', 'it'), ('state', '=', 'retired')]),
            'op_available': 0, 'op_assigned': 0, 'op_unavailable_broken': 0, 'op_maintenance': 0,
            'account_requests_pending': self.env['it_asset.account_request'].search_count([
                ('state', 'in', ('submitted', 'approved')),
            ]),
        }

        # 1. Operational Stats Grouping
        op_groups = self._read_group(op_domain, ['state', 'condition'], ['__count'])
        for state, condition, count in op_groups:
            if state == 'available':
                stats['op_available'] += count
            elif state == 'in_use':
                stats['op_assigned'] += count
            elif state == 'maintenance' or state == 'retired':
                stats['op_maintenance'] += count

        # 2. IT Ticketing stats
        # Record rules apply here: agents/managers see all tickets, regular
        # users only see their own, which is the expected dashboard behaviour.
        Ticket = self.env['it_asset.ticket']
        now = fields.Datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        ticket_open_domain = [('state', 'not in', ('resolved', 'closed', 'cancelled'))]
        ticket_overdue_domain = Ticket._get_overdue_domain(now)
        stats.update({
            'tickets_open': Ticket.search_count(ticket_open_domain),
            'tickets_overdue': Ticket.search_count(ticket_overdue_domain),
            'tickets_resolved_today': Ticket.search_count([
                ('state', 'in', ('resolved', 'closed')),
                ('resolved_date', '>=', today_start),
            ]),
            'tickets_my_open': Ticket.search_count(
                ticket_open_domain + [('assigned_to_id.user_id', '=', self.env.uid)]
            ),
        })

        # 3. Category Distribution
        cat_groups = self._read_group(domain + [('asset_type', '=', 'it')], ['category_id'], ['__count'])
        category_data = []
        
        for cat, count in cat_groups:
            if cat: 
                category_data.append({
                    'name': cat.display_name,
                    'count': count,
                    'perc': (count / (stats['total_it'] or 1)) * 100
                })

        m_domain = [('asset_id.asset_type', '=', 'it')]
        if category_ids: m_domain.append(('asset_id.category_id', 'in', category_ids))
        if date_start: m_domain.append(('maintenance_date', '>=', date_start))
        if date_end: m_domain.append(('maintenance_date', '<=', date_end))
        
        stats.update({
            'maintenance_count': self.env['it_asset.maintenance'].search_count(m_domain),
            'laptop_condition_distribution': self._get_laptop_condition_stats(date_start, date_end, category_ids),
            'category_distribution': sorted(category_data, key=lambda x: x['count'], reverse=True),
            'fleet_comparison': self._get_fleet_comparison_stats(comp_asset_cat_ids, fleet_category_ids),
            'request_stats': self._get_asset_material_request_stats()
        })
        return stats

    def _get_laptop_condition_stats(self, date_start, date_end, category_ids=None):
        laptop_cat = self.env['it_asset.category'].search([('name', 'ilike', 'laptop')], limit=1)
        if not laptop_cat: return {'total': 0, 'data': []}
        
        if category_ids and laptop_cat.id not in category_ids:
            return {'total': 0, 'data': []}
            
        domain = [('category_id', '=', laptop_cat.id)]
        if date_start: domain.append(('create_date', '>=', date_start))
        if date_end: domain.append(('create_date', '<=', date_end))

        # Read groups and map to fixed structure
        groups = self._read_group(domain, ['condition'], ['__count'])
        data_map = {cond: count for cond, count in groups}
        
        res = []
        actual_total = sum(data_map.values())
        total_for_perc = actual_total or 1
        
        definitions = [
            ('good', 'Good', '#22c55e'),
            ('degraded', 'Degraded', '#f59e0b'),
            ('broken', 'Broken', '#ef4444')
        ]
        
        for key, label, color in definitions:
            count = data_map.get(key, 0)
            res.append({
                'label': label,
                'count': count,
                'perc': (count/total_for_perc)*100,
                'color': color
            })
        return {
            'total': actual_total,
            'data': res
        }

    def _get_fleet_comparison_stats(self, asset_cat_ids=None, fleet_cat_ids=None):
        """Compare Operational Assets vs Fleet Units with specific filtering"""
        # 1. Get Operational Assets
        asset_domain = [
            ('asset_type', '=', 'operation'), 
            ('radio_mode', '=', 'digital'),
            ('category_id.name', '=', 'Radio Rig')
        ]
        if asset_cat_ids:
            asset_domain.append(('category_id', 'in', asset_cat_ids))
        asset_count = self.search_count(asset_domain)

        # 2. Get Fleet Units
        unit_domain = []
        if fleet_cat_ids:
            unit_domain.append(('category_id', 'in', fleet_cat_ids))
        unit_count = self.env['it_asset.unit'].search_count(unit_domain)

        return {
            'assets': asset_count,
            'units': unit_count,
            'ratio': (asset_count / (unit_count or 1)) * 100, # Percentage fill
            'asset_cat_ids': asset_cat_ids or [],
            'fleet_cat_ids': fleet_cat_ids or []
        }

    def _get_asset_material_request_stats(self):
        """Fetch Asset/Material Request summary for the dashboard (horizontal bar chart: Total vs Fulfilled)"""
        AssetRequest = self.env['it_asset.request']
        MaterialRequest = self.env['it_asset.material_request']

        # Total documents
        total_asset = AssetRequest.search_count([])
        total_material = MaterialRequest.search_count([])
        total_all = total_asset + total_material

        # Fulfilled documents
        fulfilled_asset = AssetRequest.search_count([('state', '=', 'fulfilled')])
        fulfilled_material = MaterialRequest.search_count([('state', '=', 'fulfilled')])
        fulfilled_all = fulfilled_asset + fulfilled_material

        # Max value for percentage calculation (avoid division by zero)
        max_val = max(total_asset, total_material, fulfilled_asset, fulfilled_material, 1)

        return {
            'total_all': total_all,
            'total_asset': total_asset,
            'total_material': total_material,
            'fulfilled_all': fulfilled_all,
            'fulfilled_asset': fulfilled_asset,
            'fulfilled_material': fulfilled_material,
            'max_val': max_val,
            # Structured data for horizontal bar chart grouped rendering
            'groups': [
                {
                    'label': 'Total Requests',
                    'bars': [
                        {'label': 'Asset Request', 'value': total_asset, 'color': '#6366f1'},
                        {'label': 'Material Request', 'value': total_material, 'color': '#a855f7'},
                    ]
                },
                {
                    'label': 'Fulfilled',
                    'bars': [
                        {'label': 'Asset Request', 'value': fulfilled_asset, 'color': '#22c55e'},
                        {'label': 'Material Request', 'value': fulfilled_material, 'color': '#16a34a'},
                    ]
                }
            ]
        }
