# -*- coding: utf-8 -*-
import base64
import binascii
import logging
import mimetypes
import re
from datetime import date, datetime, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import urlencode

from odoo import _, fields, http
from odoo.exceptions import AccessDenied, AccessError, UserError, ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)

JSON_HEADERS = {'Cache-Control': 'no-store'}

TYPE_CONFIG = {
    'asset-request': {
        'model': 'it_asset.request',
        'label': 'Permintaan Aset',
        'date_field': 'request_date',
        'report': 'it_asset.action_report_asset_request',
        'submittable': True,
        'officer_only': False,
    },
    'account-request': {
        'model': 'it_asset.account_request',
        'label': 'Permintaan Akun',
        'date_field': 'request_date',
        'report': 'it_asset.action_report_account_request',
        'submittable': True,
        'officer_only': False,
    },
    'material-request': {
        'model': 'it_asset.material_request',
        'label': 'Permintaan Material',
        'date_field': 'request_date',
        'report': 'it_asset.action_report_material_request',
        'submittable': True,
        'officer_only': False,
    },
    'damage-report': {
        'model': 'it_asset.damage_report',
        'label': 'Laporan Kerusakan',
        'date_field': 'report_date',
        'report': 'it_asset.action_report_asset_damage',
        'submittable': False,
        'officer_only': False,
    },
    'handover': {
        'model': 'it_asset.handover',
        'label': 'Handover Aset',
        'date_field': 'handover_date',
        'report': 'it_asset.action_report_asset_handover_new',
        'submittable': False,
        'officer_only': True,
    },
    'item-handover': {
        'model': 'it_asset.item.handover',
        'label': 'Serah Terima Item',
        'date_field': 'handover_date',
        'report': 'it_asset.action_report_item_handover',
        'submittable': False,
        'officer_only': True,
    },
    'asset-return': {
        'model': 'it_asset.asset_return',
        'label': 'Pengembalian Aset',
        'date_field': 'return_date',
        'report': 'it_asset.action_report_asset_return',
        'submittable': False,
        'officer_only': True,
    },
}

EMPLOYEE_TYPES = (
    'asset-request',
    'account-request',
    'material-request',
    'damage-report',
)
OFFICER_TYPES = ('handover', 'item-handover', 'asset-return')
SUBMITTABLE_TYPES = ('asset-request', 'account-request', 'material-request')
ALL_TYPES = tuple(TYPE_CONFIG)

EXCEL_METHODS = {
    'asset-request': 'export_asset_request_excel',
    'account-request': 'export_account_request_excel',
    'material-request': 'export_material_request_excel',
    'damage-report': 'export_damage_report_excel',
    'handover': 'export_handover_excel',
    'item-handover': 'export_item_handover_excel',
    'asset-return': 'export_asset_return_excel',
}

# Kept for backwards-compatible imports from earlier phase-1 code.
PHASE1_TYPES = EMPLOYEE_TYPES


def _rollback():
    try:
        request.env.cr.rollback()
    except Exception:
        _logger.exception('Could not roll back the portal request transaction')


def api_route(func):
    """Return a JSON error instead of an Odoo HTML error page."""

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except AccessError as exc:
            _rollback()
            return self._error('forbidden', str(exc), 403)
        except (UserError, ValidationError) as exc:
            _rollback()
            return self._error('validation_error', str(exc), 400)
        except Exception:
            _rollback()
            _logger.exception('IT Asset Home Portal API failure')
            return self._error(
                'server_error',
                'Terjadi kesalahan pada server. Silakan coba lagi.',
                500,
            )

    return wrapper


class ITAssetHomePortalController(http.Controller):

    # ------------------------------------------------------------------
    # Response and request helpers
    # ------------------------------------------------------------------
    def _json(self, data, status=200):
        return request.make_json_response(data, headers=JSON_HEADERS, status=status)

    def _error(self, code, message, status=400):
        return self._json({
            'error': {
                'code': code,
                'message': message,
            },
        }, status=status)

    def _payload(self):
        try:
            data = request.httprequest.get_json(silent=True)
        except Exception:
            return None
        return data if isinstance(data, dict) else None

    def _text(self, value, max_length=None):
        if value is None:
            return ''
        text = str(value).strip()
        return text[:max_length] if max_length else text

    def _truthy(self, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        return str(value or '').strip().lower() in ('1', 'true', 'yes', 'on')

    def _int_id(self, value):
        try:
            value = int(value)
        except (TypeError, ValueError):
            return None
        return value if value > 0 else None

    def _int_query(self, key, default, minimum=0, maximum=None):
        try:
            value = int(request.params.get(key, default))
        except (TypeError, ValueError):
            value = default
        value = max(minimum, value)
        if maximum is not None:
            value = min(maximum, value)
        return value

    def _date(self, value, required=True):
        if value in (None, ''):
            if required:
                raise ValidationError(_('Tanggal wajib diisi.'))
            return fields.Date.context_today(request.env.user)
        try:
            parsed = fields.Date.to_date(value)
        except (TypeError, ValueError):
            parsed = None
        if not parsed:
            raise ValidationError(_('Format tanggal tidak valid.'))
        return parsed

    def _number(self, value, label):
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValidationError(_('%s harus berupa angka.') % label)
        if number <= 0 or number != number or number == float('inf'):
            raise ValidationError(_('%s harus lebih besar dari nol.') % label)
        return number

    def _date_iso(self, value):
        if not value:
            return False
        if isinstance(value, datetime):
            value = value.date()
        if isinstance(value, date):
            return value.isoformat()
        return str(value)

    def _datetime_iso(self, value):
        if not value:
            return False
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.isoformat()
        return str(value)

    def _selection_label(self, record, field_name):
        field = record._fields.get(field_name)
        if not field or not field.selection:
            return record[field_name] or ''
        labels = dict(field.selection)
        value = record[field_name]
        return labels.get(value, value or '')

    def _non_negative(self, value, label):
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValidationError(_('%s harus berupa angka.') % label)
        if number < 0 or number != number or number == float('inf'):
            raise ValidationError(_('%s tidak boleh negatif.') % label)
        return number

    def _employee_by_id(self, value, label=_('Karyawan')):
        employee_id = self._int_id(value)
        if not employee_id:
            return request.env['hr.employee']
        employee = request.env['hr.employee'].search([
            ('id', '=', employee_id),
        ], limit=1)
        if not employee:
            raise ValidationError(_('%s tidak ditemukan.') % label)
        return employee

    def _asset_by_id(self, value):
        asset_id = self._int_id(value)
        if not asset_id:
            return request.env['it_asset.asset']
        asset = request.env['it_asset.asset'].search([
            ('id', '=', asset_id),
        ], limit=1)
        if not asset:
            raise ValidationError(_('Aset tidak ditemukan.'))
        return asset

    def _consumable_by_id(self, value):
        consumable_id = self._int_id(value)
        if not consumable_id:
            return request.env['it_asset.consumable']
        consumable = request.env['it_asset.consumable'].search([
            ('id', '=', consumable_id),
        ], limit=1)
        if not consumable:
            raise ValidationError(_('Consumable tidak ditemukan.'))
        return consumable

    def _condition_value(self, value, label=_('Kondisi')):
        condition = self._text(value, 16) or 'good'
        allowed = ['good', 'degraded', 'broken']
        if condition not in allowed:
            raise ValidationError(_('%s tidak valid.') % label)
        return condition

    def _signature_value(self, payload):
        raw = payload.get('signature')
        if not isinstance(raw, str):
            raise ValidationError(_('Tanda tangan wajib diisi.'))
        raw = raw.strip()
        if raw.startswith('data:'):
            _header, _sep, raw = raw.partition(',')
        raw = re.sub(r'\s+', '', raw)
        if not raw:
            raise ValidationError(_('Tanda tangan wajib diisi.'))
        if len(raw) > 3_000_000:
            raise ValidationError(_('Ukuran tanda tangan terlalu besar.'))
        try:
            base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError):
            raise ValidationError(_('Format tanda tangan tidak valid.'))
        return raw

    def _record_employee(self, record):
        if 'employee_id' in record._fields and record.employee_id:
            return record.employee_id
        if 'sender_id' in record._fields and record.sender_id:
            return record.sender_id
        if 'receiver_id' in record._fields and record.receiver_id:
            return record.receiver_id
        return request.env['hr.employee']

    def _record_department(self, record):
        if 'department_id' in record._fields and record.department_id:
            return record.department_id
        employee = self._record_employee(record)
        return employee.department_id if employee else request.env['hr.department']

    def _consumable_payload(self, consumable):
        if not consumable:
            return None
        return {
            'id': consumable.id,
            'label': consumable.name,
            'name': consumable.name,
            'qty_available': consumable.qty_available,
            'uom': consumable.uom_id.name or '',
        }

    def _accessory_payload(self, accessory):
        return {
            'id': accessory.id,
            'name': accessory.name or '',
            'quantity': accessory.quantity,
            'condition': accessory.condition,
            'condition_label': self._selection_label(accessory, 'condition'),
            'serial_number': accessory.serial_number or '',
        }

    def _item_line_payload(self, line):
        return {
            'id': line.id,
            'item_type': line.item_type,
            'item_type_label': self._selection_label(line, 'item_type'),
            'asset': self._asset_payload(line.asset_id),
            'consumable': self._consumable_payload(line.consumable_id),
            'quantity': line.quantity,
            'notes': line.notes or '',
            'item_display': line.item_display or '',
            'qty_available': line.qty_available,
            'uom': line.uom_name or '',
        }

    def _return_line_payload(self, line):
        return {
            'id': line.id,
            'item_type': line.item_type,
            'item_type_label': self._selection_label(line, 'item_type'),
            'asset': self._asset_payload(line.asset_id),
            'consumable': self._consumable_payload(line.consumable_id),
            'name': line.name or '',
            'quantity': line.quantity,
            'condition': line.condition,
            'condition_label': self._selection_label(line, 'condition'),
            'serial_number': line.serial_number or '',
            'notes': line.notes or '',
            'source_type': line.source_type or '',
            'source_reference': line.source_reference or '',
        }

    # ------------------------------------------------------------------
    # Identity and access
    # ------------------------------------------------------------------
    def _session_user(self):
        user = request.env.user
        if not user or user._is_public():
            return request.env['res.users']
        return user

    def _employee(self, user=None):
        user = user or self._session_user()
        if not user:
            return request.env['hr.employee']
        employee = user.employee_id
        if employee:
            return employee
        # A few installations do not set res.users.employee_id, even when
        # the employee record is linked back to the user.
        return request.env['hr.employee'].sudo().search([
            ('user_id', '=', user.id),
        ], limit=1)

    def _is_officer(self, user=None):
        user = user or self._session_user()
        return bool(user) and user.has_group('it_asset.group_it_asset_officer')

    def _guard(self, auth=True, employee=False, officer=False, csrf=False):
        if auth:
            user = self._session_user()
            if not user:
                return self._error(
                    'auth_required',
                    _('Silakan login dengan akun Odoo untuk membuka formulir ini.'),
                    401,
                )
            if officer and not self._is_officer(user):
                return self._error(
                    'forbidden',
                    _('Formulir ini hanya dapat digunakan oleh IT Officer.'),
                    403,
                )
            if employee and not self._employee(user):
                return self._error(
                    'employee_missing',
                    _('Akun Anda belum terhubung ke data karyawan. Hubungi IT.'),
                    403,
                )
        if csrf:
            token = request.httprequest.headers.get('X-CSRF-Token', '')
            if not token or not request.validate_csrf(token):
                return self._error(
                    'csrf_invalid',
                    _('Sesi formulir tidak valid. Muat ulang halaman lalu coba lagi.'),
                    403,
                )
        return None

    def _user_payload(self, user):
        return {
            'id': user.id,
            'name': user.name,
            'login': user.login,
            'email': user.email or '',
        }

    def _employee_payload(self, employee):
        if not employee:
            return None
        job = employee.job_id if 'job_id' in employee._fields else False
        return {
            'id': employee.id,
            'name': employee.name,
            'department': employee.department_id.name or '',
            'job_title': job.name if job else '',
        }

    def _asset_payload(self, asset):
        if not asset:
            return None
        return {
            'id': asset.id,
            'label': asset.asset_display_name or asset.name,
            'name': asset.name,
            'asset_tag': asset.asset_tag or '',
            'serial': asset.lot_id.name or '',
            'state': asset.state,
            'state_label': self._selection_label(asset, 'state'),
            'condition': asset.condition,
            'condition_label': self._selection_label(asset, 'condition'),
            'employee': asset.employee_id.name or '',
            'unit': asset.unit_id.name or '',
        }

    def _session_payload(self):
        user = self._session_user()
        db = request.db or request.session.db or ''
        if not user:
            return {
                'authenticated': False,
                'user': None,
                'employee': None,
                'is_officer': False,
                'is_manager': False,
                'csrf_token': request.csrf_token(),
                'db': db,
            }
        employee = self._employee(user)
        return {
            'authenticated': True,
            'user': self._user_payload(user),
            'employee': self._employee_payload(employee),
            'is_officer': self._is_officer(user),
            'is_manager': user.has_group('it_asset.group_it_asset_manager'),
            'csrf_token': request.csrf_token(),
            'db': db,
        }

    # ------------------------------------------------------------------
    # Record lookups
    # ------------------------------------------------------------------
    def _get_record(self, rtype, record_id):
        config = TYPE_CONFIG.get(rtype)
        if not config:
            return None, self._error(
                'invalid_type',
                _('Jenis formulir tidak dikenal.'),
                404,
            )
        record = request.env[config['model']].search([
            ('id', '=', record_id),
        ], limit=1)
        if not record:
            return None, self._error(
                'not_found',
                _('Dokumen tidak ditemukan atau bukan milik Anda.'),
                404,
            )
        return record, None

    def _own_domain(self, user):
        return [('employee_id.user_id', '=', user.id)]

    def _scope_domain(self, rtype, user, scope):
        if scope == 'all':
            return []
        if rtype in ('handover', 'item-handover', 'asset-return'):
            return [
                '|',
                ('sender_id.user_id', '=', user.id),
                ('receiver_id.user_id', '=', user.id),
            ]
        return self._own_domain(user)

    # ------------------------------------------------------------------
    # Serializers
    # ------------------------------------------------------------------
    def _serialize_list(self, record, rtype):
        config = TYPE_CONFIG[rtype]
        summary = ''
        if rtype == 'asset-request':
            summary = record.category_id.name or ''
        elif rtype == 'account-request':
            summary = self._selection_label(record, 'account_type')
        elif rtype == 'material-request':
            summary = '%s item' % len(record.line_ids)
        elif rtype == 'damage-report':
            summary = record.asset_id.asset_display_name or record.asset_id.name or ''
        elif rtype == 'handover':
            summary = record.asset_id.asset_display_name or record.asset_id.name or ''
        elif rtype == 'item-handover':
            summary = '%s item' % len(record.line_ids)
        elif rtype == 'asset-return':
            summary = '%s item' % len(record.line_ids)

        employee = self._record_employee(record)
        department = self._record_department(record)
        return {
            'type': rtype,
            'type_label': config['label'],
            'id': record.id,
            'name': record.name,
            'state': record.state,
            'state_label': self._selection_label(record, 'state'),
            'date': self._date_iso(record[config['date_field']]),
            'employee': self._employee_payload(employee),
            'department': department.name or '',
            'summary': summary,
            'created_at': self._datetime_iso(record.create_date),
        }

    def _serialize_detail(self, record, rtype):
        config = TYPE_CONFIG[rtype]
        employee = self._record_employee(record)
        department = self._record_department(record)
        values = {
            'type': rtype,
            'type_label': config['label'],
            'id': record.id,
            'name': record.name,
            'state': record.state,
            'state_label': self._selection_label(record, 'state'),
            'date': self._date_iso(record[config['date_field']]),
            'employee': self._employee_payload(employee),
            'department': department.name or '',
            'created_at': self._datetime_iso(record.create_date),
            'updated_at': self._datetime_iso(record.write_date),
            'can_edit': record.state == 'draft',
            'can_download_pdf': bool(config['report']),
            'can_download_excel': bool(EXCEL_METHODS.get(rtype)),
            'officer_only': bool(config['officer_only']),
            'has_signature': bool(
                record.signature if 'signature' in record._fields else False
            ),
        }
        if 'sender_id' in record._fields:
            values['sender'] = self._employee_payload(record.sender_id)
        if 'receiver_id' in record._fields:
            values['receiver'] = self._employee_payload(record.receiver_id)

        if rtype == 'asset-request':
            values.update({
                'category': {
                    'id': record.category_id.id,
                    'name': record.category_id.name or '',
                } if record.category_id else None,
                'reason': record.reason or '',
            })
        elif rtype == 'account-request':
            values.update({
                'account_type': record.account_type,
                'account_type_label': self._selection_label(record, 'account_type'),
                'reason': record.reason or '',
            })
        elif rtype == 'material-request':
            lines = []
            for line in record.line_ids:
                lines.append({
                    'id': line.id,
                    'name': line.name or '',
                    'description': line.description or '',
                    'quantity': line.quantity,
                    'uom': line.uom or 'Unit',
                    'purpose': line.purpose or '',
                    'reason': line.reason or '',
                    'notes': line.notes or '',
                    'qty_fulfilled': line.qty_fulfilled,
                    'qty_remaining': line.qty_remaining,
                    'fulfillment_status': line.fulfillment_status,
                    'fulfillment_status_label': self._selection_label(
                        line, 'fulfillment_status'
                    ),
                })
            values.update({
                'priority': record.priority,
                'priority_label': self._selection_label(record, 'priority'),
                'reason': record.reason or '',
                'notes': record.notes or '',
                'lines': lines,
            })
        elif rtype == 'damage-report':
            values.update({
                'asset': self._asset_payload(record.asset_id),
                'damage_type': record.damage_type,
                'damage_type_label': self._selection_label(record, 'damage_type'),
                'description': record.description or '',
                'action_taken': record.action_taken or '',
                'approvals': {
                    'verified_by': record.verified_by_id.name or '',
                    'known_by': record.known_by_id.name or '',
                    'approved_by': record.approved_by_id.name or '',
                },
            })
        elif rtype == 'handover':
            values.update({
                'asset': self._asset_payload(record.asset_id),
                'notes': record.notes or '',
                'accessories': [
                    self._accessory_payload(accessory)
                    for accessory in record.accessory_ids
                ],
            })
        elif rtype == 'item-handover':
            values.update({
                'notes': record.notes or '',
                'item_lines': [
                    self._item_line_payload(line) for line in record.line_ids
                ],
                'total_items': record.total_items,
                'total_consumable_qty': record.total_consumable_qty,
            })
        elif rtype == 'asset-return':
            values.update({
                'notes': record.notes or '',
                'return_lines': [
                    self._return_line_payload(line) for line in record.line_ids
                ],
                'total_items': record.total_items,
            })
        return values

    # ------------------------------------------------------------------
    # Input validation and creation
    # ------------------------------------------------------------------
    def _line_values(self, line):
        name = self._text(line.get('name'), 160)
        if not name:
            raise ValidationError(_('Nama item wajib diisi.'))
        return {
            'name': name,
            'description': self._text(line.get('description'), 255),
            'quantity': self._number(line.get('quantity', 1), _('Jumlah')),
            'uom': self._text(line.get('uom'), 40) or 'Unit',
            'purpose': self._text(line.get('purpose'), 255),
            'reason': self._text(line.get('reason'), 255),
            'notes': self._text(line.get('notes')),
        }

    def _accessory_values(self, raw):
        name = self._text(raw.get('name'), 160)
        if not name:
            raise ValidationError(_('Nama aksesori wajib diisi.'))
        return {
            'name': name,
            'quantity': self._number(raw.get('quantity', 1), _('Jumlah')),
            'condition': self._condition_value(raw.get('condition')),
            'serial_number': self._text(raw.get('serial_number'), 120),
        }

    def _item_line_values(self, raw):
        item_type = self._text(raw.get('item_type'), 16)
        asset = self._asset_by_id(raw.get('asset_id'))
        consumable = self._consumable_by_id(raw.get('consumable_id'))
        if item_type not in ('asset', 'consumable'):
            item_type = 'asset' if asset else ('consumable' if consumable else '')
        if item_type == 'asset':
            if not asset:
                raise ValidationError(_('Pilih aset untuk baris ini.'))
            if asset.state == 'retired':
                raise ValidationError(_('Aset retired tidak dapat diserahterimakan.'))
            consumable = request.env['it_asset.consumable']
            quantity = 1.0
        elif item_type == 'consumable':
            if not consumable:
                raise ValidationError(_('Pilih consumable untuk baris ini.'))
            asset = request.env['it_asset.asset']
            quantity = self._number(raw.get('quantity', 1), _('Jumlah'))
        else:
            raise ValidationError(_('Pilih jenis item.'))
        return {
            'item_type': item_type,
            'asset_id': asset.id if asset else False,
            'consumable_id': consumable.id if consumable else False,
            'quantity': quantity,
            'notes': self._text(raw.get('notes')),
        }

    def _employee_for_payload(self, payload, key, fallback=None, label=_('Karyawan')):
        employee = self._employee_by_id(payload.get(key), label)
        return employee or fallback or request.env['hr.employee']

    def _build_values(self, rtype, payload, record=None):
        user = self._session_user()
        employee = self._employee(user)
        if not employee:
            raise ValidationError(
                _('Akun Anda belum terhubung ke data karyawan. Hubungi IT.')
            )

        if rtype == 'asset-request':
            category_id = self._int_id(payload.get('category_id'))
            category = request.env['it_asset.category'].search([
                ('id', '=', category_id),
            ], limit=1) if category_id else None
            if not category:
                raise ValidationError(_('Pilih kategori aset.'))
            values = {
                'category_id': category.id,
                'request_date': self._date(payload.get('request_date')),
                'reason': self._text(payload.get('reason')),
            }
        elif rtype == 'account-request':
            account_type = self._text(payload.get('account_type'), 40)
            allowed = [key for key, _label in request.env[
                'it_asset.account_request'
            ]._fields['account_type'].selection]
            if account_type not in allowed:
                raise ValidationError(_('Pilih jenis akun.'))
            values = {
                'account_type': account_type,
                'request_date': self._date(payload.get('request_date')),
                'reason': self._text(payload.get('reason')),
            }
        elif rtype == 'material-request':
            priority = self._text(payload.get('priority'), 8) or 'p2'
            allowed = [key for key, _label in request.env[
                'it_asset.material_request'
            ]._fields['priority'].selection]
            if priority not in allowed:
                raise ValidationError(_('Prioritas tidak valid.'))
            values = {
                'priority': priority,
                'request_date': self._date(payload.get('request_date')),
                'reason': self._text(payload.get('reason')),
                'notes': self._text(payload.get('notes')),
            }
            raw_lines = payload.get('lines')
            if raw_lines is not None:
                if not isinstance(raw_lines, list):
                    raise ValidationError(_('Daftar item tidak valid.'))
                if len(raw_lines) > 50:
                    raise ValidationError(_('Maksimal 50 baris item.'))
                commands = []
                existing_ids = set(record.line_ids.ids) if record else set()
                for raw_line in raw_lines:
                    if not isinstance(raw_line, dict):
                        raise ValidationError(_('Baris item tidak valid.'))
                    line_values = self._line_values(raw_line)
                    line_id = self._int_id(raw_line.get('id'))
                    if line_id:
                        if line_id not in existing_ids:
                            raise ValidationError(
                                _('Baris item tidak ditemukan pada dokumen ini.')
                            )
                        commands.append((1, line_id, line_values))
                    else:
                        commands.append((0, 0, line_values))
                values['line_ids'] = commands
        elif rtype == 'damage-report':
            asset_id = self._int_id(payload.get('asset_id'))
            asset = request.env['it_asset.asset'].search([
                ('id', '=', asset_id),
            ], limit=1) if asset_id else None
            if not asset:
                raise ValidationError(_('Pilih aset yang mengalami kerusakan.'))
            if not self._is_officer(user):
                owner = asset.employee_id.user_id
                if not owner or owner.id != user.id:
                    raise AccessError(
                        _('Anda hanya dapat melaporkan aset yang ditugaskan kepada Anda.')
                    )
            damage_type = self._text(payload.get('damage_type'), 32)
            allowed = [key for key, _label in request.env[
                'it_asset.damage_report'
            ]._fields['damage_type'].selection]
            if damage_type not in allowed:
                raise ValidationError(_('Pilih jenis kerusakan.'))
            description = self._text(payload.get('description'))
            if len(description) < 5:
                raise ValidationError(_('Jelaskan kerusakan minimal 5 karakter.'))
            values = {
                'asset_id': asset.id,
                'report_date': self._date(payload.get('report_date')),
                'damage_type': damage_type,
                'description': description,
                'action_taken': self._text(payload.get('action_taken')),
            }
        elif rtype == 'handover':
            asset = self._asset_by_id(payload.get('asset_id')) or (
                record.asset_id if record else request.env['it_asset.asset']
            )
            if not asset:
                raise ValidationError(_('Pilih aset yang akan diserahterimakan.'))
            sender = self._employee_for_payload(
                payload,
                'sender_id',
                record.sender_id if record else employee,
                _('Pengirim'),
            )
            receiver = self._employee_for_payload(
                payload,
                'receiver_id',
                record.receiver_id if record else request.env['hr.employee'],
                _('Penerima'),
            )
            if not sender:
                sender = employee
            if not receiver:
                raise ValidationError(_('Pilih karyawan penerima.'))
            values = {
                'asset_id': asset.id,
                'sender_id': sender.id,
                'receiver_id': receiver.id,
                'handover_date': self._date(payload.get('handover_date')),
                'notes': self._text(payload.get('notes')),
            }
            raw_accessories = payload.get('accessories')
            if raw_accessories is not None:
                if not isinstance(raw_accessories, list):
                    raise ValidationError(_('Daftar aksesori tidak valid.'))
                if len(raw_accessories) > 50:
                    raise ValidationError(_('Maksimal 50 aksesori.'))
                commands = []
                existing_ids = set(record.accessory_ids.ids) if record else set()
                for raw_accessory in raw_accessories:
                    if not isinstance(raw_accessory, dict):
                        raise ValidationError(_('Baris aksesori tidak valid.'))
                    accessory_values = self._accessory_values(raw_accessory)
                    accessory_id = self._int_id(raw_accessory.get('id'))
                    if accessory_id:
                        if accessory_id not in existing_ids:
                            raise ValidationError(
                                _('Aksesori tidak ditemukan pada dokumen ini.')
                            )
                        commands.append((1, accessory_id, accessory_values))
                    else:
                        commands.append((0, 0, accessory_values))
                values['accessory_ids'] = commands
        elif rtype == 'item-handover':
            sender = self._employee_for_payload(
                payload,
                'sender_id',
                record.sender_id if record else employee,
                _('Pengirim'),
            )
            receiver = self._employee_for_payload(
                payload,
                'receiver_id',
                record.receiver_id if record else request.env['hr.employee'],
                _('Penerima'),
            )
            if not sender:
                sender = employee
            if not receiver:
                raise ValidationError(_('Pilih karyawan penerima.'))
            values = {
                'sender_id': sender.id,
                'receiver_id': receiver.id,
                'handover_date': self._date(payload.get('handover_date')),
                'notes': self._text(payload.get('notes')),
            }
            raw_lines = payload.get('lines')
            if raw_lines is not None:
                if not isinstance(raw_lines, list):
                    raise ValidationError(_('Daftar item tidak valid.'))
                if len(raw_lines) > 100:
                    raise ValidationError(_('Maksimal 100 baris item.'))
                commands = []
                existing_ids = set(record.line_ids.ids) if record else set()
                for raw_line in raw_lines:
                    if not isinstance(raw_line, dict):
                        raise ValidationError(_('Baris item tidak valid.'))
                    line_values = self._item_line_values(raw_line)
                    line_id = self._int_id(raw_line.get('id'))
                    if line_id:
                        if line_id not in existing_ids:
                            raise ValidationError(
                                _('Baris item tidak ditemukan pada dokumen ini.')
                            )
                        commands.append((1, line_id, line_values))
                    else:
                        commands.append((0, 0, line_values))
                values['line_ids'] = commands
        elif rtype == 'asset-return':
            sender = self._employee_for_payload(
                payload,
                'sender_id',
                record.sender_id if record else employee,
                _('Pengembali'),
            )
            receiver = self._employee_for_payload(
                payload,
                'receiver_id',
                record.receiver_id if record else employee,
                _('Penerima IT'),
            )
            if not sender:
                sender = employee
            if not receiver:
                receiver = employee
            return_date = (
                self._date(payload.get('return_date'))
                if payload.get('return_date')
                else (record.return_date if record else fields.Date.context_today(request.env.user))
            )
            values = {
                'sender_id': sender.id,
                'receiver_id': receiver.id,
                'return_date': return_date,
                'notes': self._text(payload.get('notes')),
            }
        else:
            raise ValidationError(_('Jenis formulir tidak dikenal.'))

        if record is None and rtype in EMPLOYEE_TYPES:
            values['employee_id'] = employee.id
            if rtype == 'damage-report':
                values['user_id'] = employee.id
        return values

    def _save_request(self, rtype, payload, record=None):
        if record is not None and record.state != 'draft':
            raise UserError(
                _('Dokumen ini sudah dikirim dan tidak dapat diubah lagi.')
            )
        values = self._build_values(rtype, payload, record)
        if record is None:
            record = request.env[TYPE_CONFIG[rtype]['model']].create(values)
        else:
            record.write(values)

        submit = self._truthy(payload.get('submit'))
        if submit and TYPE_CONFIG[rtype]['submittable']:
            if rtype == 'material-request' and not record.line_ids:
                raise ValidationError(_('Tambahkan minimal satu item material.'))
            record.action_submit()
        return record

    # ------------------------------------------------------------------
    # Public-ish config/session
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/config',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
        save_session=False,
    )
    @api_route
    def config(self, **kwargs):
        account_field = request.env['it_asset.account_request']._fields['account_type']
        damage_field = request.env['it_asset.damage_report']._fields['damage_type']
        priority_field = request.env['it_asset.material_request']._fields['priority']
        condition_field = request.env[
            'it_asset.handover.accessory'
        ]._fields['condition']
        item_type_field = request.env[
            'it_asset.item.handover.line'
        ]._fields['item_type']
        return_type_field = request.env[
            'it_asset.asset_return.line'
        ]._fields['item_type']
        return self._json({
            'app_name': 'IT Self Service',
            'company': request.env.company.name or 'IT Support',
            'api_base': '/ui/api/home',
            'ticket_base': '/ui/home/ticket',
            'limits': {
                'reason_max': 5000,
                'notes_max': 5000,
                'lines_max': 50,
            },
            'choices': {
                'account_types': [
                    {'value': value, 'label': label}
                    for value, label in account_field.selection
                ],
                'damage_types': [
                    {'value': value, 'label': label}
                    for value, label in damage_field.selection
                ],
                'priorities': [
                    {'value': value, 'label': label}
                    for value, label in priority_field.selection
                ],
                'conditions': [
                    {'value': value, 'label': label}
                    for value, label in condition_field.selection
                ],
                'item_types': [
                    {'value': value, 'label': label}
                    for value, label in item_type_field.selection
                ],
                'return_item_types': [
                    {'value': value, 'label': label}
                    for value, label in return_type_field.selection
                ],
            },
            'types': [
                {
                    'value': key,
                    'label': config['label'],
                    'submittable': config['submittable'],
                    'officer_only': config['officer_only'],
                }
                for key, config in TYPE_CONFIG.items()
            ],
        })

    def _safe_portal_path(self, value):
        if not isinstance(value, str):
            return '/ui/home'
        if not value.startswith('/ui/home'):
            return '/ui/home'
        if value.startswith('/ui/home/login'):
            return '/ui/home'
        if '..' in value or '\\' in value or '\r' in value or '\n' in value:
            return '/ui/home'
        return value

    def _login_error(self, code, redirect):
        return request.redirect(
            '/ui/home/login?' + urlencode({
                'error': code,
                'redirect': redirect,
            }),
            303,
        )

    @http.route(
        '/ui/api/home/login',
        type='http',
        auth='none',
        methods=['GET', 'POST'],
        csrf=True,
    )
    def portal_login(self, **kwargs):
        redirect = self._safe_portal_path(request.params.get('redirect'))
        if request.httprequest.method == 'GET':
            return request.redirect(
                '/ui/home/login?' + urlencode({'redirect': redirect}),
                303,
            )

        from odoo.addons.web.controllers.utils import (
            _get_login_redirect_url,
            ensure_db,
        )

        ensure_db(
            redirect='/ui/home/login?' + urlencode({
                'error': 'db',
                'redirect': redirect,
            })
        )

        login = self._text(request.params.get('login'), 120)
        password = request.params.get('password') or ''
        if not login or not password:
            return self._login_error('invalid', redirect)

        try:
            auth_info = request.session.authenticate(
                request.db,
                {
                    'login': login,
                    'password': password,
                    'type': 'password',
                },
            )
        except AccessDenied:
            return self._login_error('invalid', redirect)
        except Exception:
            _logger.exception('IT Asset Home Portal login failure')
            return self._login_error('error', redirect)

        if not auth_info or not auth_info.get('uid'):
            return self._login_error('invalid', redirect)

        return request.redirect(
            _get_login_redirect_url(auth_info['uid'], redirect=redirect),
            303,
        )

    @http.route(
        '/ui/api/home/session',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def session(self, **kwargs):
        # Persist the anonymous session before issuing a CSRF token for the
        # custom login form. Without touch(), Odoo may issue a token without
        # storing the matching session id.
        request.session.touch()
        return self._json(self._session_payload())

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/lookups/categories',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def lookup_categories(self, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        query = self._text(request.params.get('q'), 120)
        domain = []
        if query:
            domain.append(('name', 'ilike', query))
        categories = request.env['it_asset.category'].search(
            domain, order='name, id', limit=20
        )
        return self._json({
            'items': [{
                'id': category.id,
                'label': category.name,
                'sublabel': _('Consumable') if category.is_consumable else '',
            } for category in categories],
        })

    @http.route(
        '/ui/api/home/lookups/assets',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def lookup_assets(self, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        user = self._session_user()
        scope = self._text(request.params.get('scope'), 16) or 'own'
        query = self._text(request.params.get('q'), 120)
        domain = [('state', '!=', 'retired')]
        if scope != 'all' or not self._is_officer(user):
            domain.append(('employee_id.user_id', '=', user.id))
        if query:
            domain.extend([
                '|', '|',
                ('name', 'ilike', query),
                ('asset_tag', 'ilike', query),
                ('lot_id.name', 'ilike', query),
            ])
        assets = request.env['it_asset.asset'].search(
            domain, order='name, id', limit=20
        )
        return self._json({
            'items': [{
                'id': asset.id,
                'label': asset.asset_display_name or asset.name,
                'sublabel': ' • '.join(filter(None, [
                    asset.asset_tag or '',
                    asset.lot_id.name or '',
                    asset.employee_id.name or '',
                ])),
                'meta': self._asset_payload(asset),
            } for asset in assets],
        })

    @http.route(
        '/ui/api/home/lookups/consumables',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def lookup_consumables(self, **kwargs):
        error = self._guard(auth=True, officer=True)
        if error:
            return error
        query = self._text(request.params.get('q'), 120)
        domain = []
        if query:
            domain.append(('name', 'ilike', query))
        consumables = request.env['it_asset.consumable'].search(
            domain, order='name, id', limit=20
        )
        return self._json({
            'items': [{
                'id': consumable.id,
                'label': consumable.name,
                'sublabel': '%s %s tersedia' % (
                    consumable.qty_available,
                    consumable.uom_id.name or '',
                ).strip(),
            } for consumable in consumables],
        })

    @http.route(
        '/ui/api/home/lookups/employees',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def lookup_employees(self, **kwargs):
        error = self._guard(auth=True, officer=True)
        if error:
            return error
        query = self._text(request.params.get('q'), 120)
        domain = []
        if query:
            domain.append(('name', 'ilike', query))
        employees = request.env['hr.employee'].search(
            domain, order='name, id', limit=20
        )
        return self._json({
            'items': [{
                'id': employee.id,
                'label': employee.name,
                'sublabel': ' • '.join(filter(None, [
                    employee.department_id.name or '',
                    employee.job_id.name if 'job_id' in employee._fields else '',
                ])),
            } for employee in employees],
        })

    # ------------------------------------------------------------------
    # Request list and detail
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/requests',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def list_requests(self, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        user = self._session_user()
        rtype = self._text(request.params.get('type'), 32) or 'all'
        scope = self._text(request.params.get('scope'), 16) or 'mine'
        limit = self._int_query('limit', 20, minimum=1, maximum=50)
        offset = self._int_query('offset', 0, minimum=0, maximum=10000)
        if rtype != 'all' and rtype not in TYPE_CONFIG:
            return self._error('invalid_type', _('Jenis formulir tidak dikenal.'), 400)
        is_officer = self._is_officer(user)
        if scope == 'all' and not is_officer:
            return self._error('forbidden', _('Akses khusus IT Officer.'), 403)

        selected_types = [rtype] if rtype != 'all' else list(
            ALL_TYPES if is_officer else EMPLOYEE_TYPES
        )
        counts = {}
        all_items = []
        for key in selected_types:
            config = TYPE_CONFIG[key]
            domain = self._scope_domain(key, user, scope)
            model = request.env[config['model']]
            counts[key] = model.search_count(domain)
            fetch_limit = limit + offset if rtype == 'all' else limit
            records = model.search(
                domain,
                order='create_date desc, id desc',
                limit=fetch_limit,
                offset=0 if rtype == 'all' else offset,
            )
            all_items.extend(self._serialize_list(record, key) for record in records)

        if rtype == 'all':
            all_items.sort(
                key=lambda item: (item.get('created_at') or '', item['id']),
                reverse=True,
            )
            all_items = all_items[offset:offset + limit]

        total = sum(counts.values()) if rtype == 'all' else counts.get(rtype, 0)
        return self._json({
            'type': rtype,
            'scope': scope,
            'items': all_items,
            'counts': counts,
            'total': total,
        })

    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def get_request(self, rtype, record_id, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        return self._json(self._serialize_detail(record, rtype))

    # ------------------------------------------------------------------
    # Request create/update/submit
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/requests/<string:rtype>',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def create_request(self, rtype, **kwargs):
        config = TYPE_CONFIG.get(rtype)
        if not config:
            return self._error(
                'invalid_type',
                _('Jenis formulir tidak dikenal.'),
                400,
            )
        error = self._guard(
            auth=True,
            employee=True,
            officer=config['officer_only'],
            csrf=True,
        )
        if error:
            return error
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        record = self._save_request(rtype, payload)
        return self._json(self._serialize_detail(record, rtype), status=201)

    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>',
        type='http',
        auth='public',
        methods=['PATCH', 'PUT'],
        csrf=False,
    )
    @api_route
    def update_request(self, rtype, record_id, **kwargs):
        config = TYPE_CONFIG.get(rtype)
        if not config:
            return self._error(
                'invalid_type',
                _('Jenis formulir tidak dikenal.'),
                400,
            )
        error = self._guard(
            auth=True,
            employee=True,
            officer=config['officer_only'],
            csrf=True,
        )
        if error:
            return error
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        record = self._save_request(rtype, payload, record)
        return self._json(self._serialize_detail(record, rtype))

    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>/submit',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def submit_request(self, rtype, record_id, **kwargs):
        error = self._guard(auth=True, employee=True, csrf=True)
        if error:
            return error
        config = TYPE_CONFIG.get(rtype)
        if not config or not config['submittable']:
            return self._error(
                'invalid_type',
                _('Jenis formulir ini tidak memiliki proses kirim.'),
                400,
            )
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        if record.state != 'draft':
            return self._error(
                'invalid_state',
                _('Hanya dokumen draft yang dapat dikirim.'),
                400,
            )
        if rtype == 'material-request' and not record.line_ids:
            return self._error(
                'lines_required',
                _('Tambahkan minimal satu item material.'),
                400,
            )
        record.action_submit()
        return self._json(self._serialize_detail(record, rtype))

    # ------------------------------------------------------------------
    # Officer actions and signatures
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>/sign',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def sign_request(self, rtype, record_id, **kwargs):
        if rtype not in OFFICER_TYPES:
            return self._error(
                'invalid_type',
                _('Dokumen ini tidak memiliki proses tanda tangan.'),
                400,
            )
        error = self._guard(auth=True, employee=True, officer=True, csrf=True)
        if error:
            return error
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        signature = self._signature_value(payload)
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        if record.state != 'draft':
            return self._error(
                'invalid_state',
                _('Hanya dokumen draft yang dapat ditandatangani.'),
                400,
            )
        record.write({'signature': signature})
        if rtype in ('handover', 'item-handover'):
            record.action_sign()
        elif rtype == 'asset-return':
            record.action_confirm()
        return self._json(self._serialize_detail(record, rtype))

    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>/action',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def request_action(self, rtype, record_id, **kwargs):
        error = self._guard(auth=True, employee=True, officer=True, csrf=True)
        if error:
            return error
        if rtype in OFFICER_TYPES:
            return self._error(
                'invalid_type',
                _('Gunakan aksi tanda tangan untuk dokumen ini.'),
                400,
            )
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        action = self._text(payload.get('action'), 24)
        actions = {
            'asset-request': {
                'approve': 'action_approve',
                'reject': 'action_reject',
                'fulfill': 'action_fulfill',
            },
            'account-request': {
                'approve': 'action_approve',
                'reject': 'action_reject',
                'fulfill': 'action_fulfill',
            },
            'material-request': {
                'approve': 'action_approve',
                'reject': 'action_reject',
            },
            'damage-report': {
                'confirm': 'action_confirm',
                'resolve': 'action_resolve',
            },
        }
        method_name = actions.get(rtype, {}).get(action)
        if not method_name:
            return self._error(
                'invalid_action',
                _('Aksi tidak valid untuk dokumen ini.'),
                400,
            )
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        getattr(record, method_name)()
        return self._json(self._serialize_detail(record, rtype))

    @http.route(
        '/ui/api/home/requests/asset-return/<int:record_id>/load-items',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def load_return_items(self, record_id, **kwargs):
        error = self._guard(auth=True, employee=True, officer=True, csrf=True)
        if error:
            return error
        record, error = self._get_record('asset-return', record_id)
        if error:
            return error
        if record.state != 'draft':
            return self._error(
                'invalid_state',
                _('Item hanya dapat dimuat pada draft pengembalian.'),
                400,
            )
        record.action_load_items()
        return self._json(self._serialize_detail(record, 'asset-return'))

    @http.route(
        '/ui/api/home/requests/asset-return/<int:record_id>/lines',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def update_return_lines(self, record_id, **kwargs):
        error = self._guard(auth=True, employee=True, officer=True, csrf=True)
        if error:
            return error
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        raw_lines = payload.get('lines')
        if not isinstance(raw_lines, list):
            return self._error('invalid_lines', _('Daftar item tidak valid.'), 400)
        if len(raw_lines) > 100:
            return self._error('too_many_lines', _('Maksimal 100 baris item.'), 400)
        record, error = self._get_record('asset-return', record_id)
        if error:
            return error
        if record.state != 'draft':
            return self._error(
                'invalid_state',
                _('Item hanya dapat diubah pada draft pengembalian.'),
                400,
            )
        existing_ids = set(record.line_ids.ids)
        for raw_line in raw_lines:
            if not isinstance(raw_line, dict):
                raise ValidationError(_('Baris item tidak valid.'))
            line_id = self._int_id(raw_line.get('id'))
            if not line_id or line_id not in existing_ids:
                raise ValidationError(_('Baris item tidak ditemukan pada dokumen ini.'))
            line = record.line_ids.filtered(lambda item: item.id == line_id)
            line_values = {}
            if 'condition' in raw_line:
                line_values['condition'] = self._condition_value(
                    raw_line.get('condition')
                )
            if 'notes' in raw_line:
                line_values['notes'] = self._text(raw_line.get('notes'))
            if line_values:
                line.write(line_values)
        return self._json(self._serialize_detail(record, 'asset-return'))

    @http.route(
        '/ui/api/home/requests/material-request/<int:record_id>/fulfill',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
    )
    @api_route
    def fulfill_material_request(self, record_id, **kwargs):
        error = self._guard(auth=True, employee=True, officer=True, csrf=True)
        if error:
            return error
        payload = self._payload()
        if payload is None:
            return self._error('invalid_json', _('Format permintaan tidak valid.'), 400)
        raw_lines = payload.get('lines')
        if not isinstance(raw_lines, list):
            return self._error('invalid_lines', _('Daftar item tidak valid.'), 400)
        record, error = self._get_record('material-request', record_id)
        if error:
            return error
        action = record.action_fulfill()
        wizard = request.env[
            'it_asset.material_request.fulfill.wizard'
        ].browse(action.get('res_id')).exists()
        if not wizard:
            raise UserError(_('Wizard fulfillment tidak dapat dibuat.'))
        wanted = {}
        for raw_line in raw_lines:
            if not isinstance(raw_line, dict):
                raise ValidationError(_('Baris fulfillment tidak valid.'))
            line_id = self._int_id(raw_line.get('id'))
            if not line_id:
                raise ValidationError(_('Baris material tidak valid.'))
            wanted[line_id] = self._non_negative(
                raw_line.get('qty_to_fulfill', 0),
                _('Jumlah fulfillment'),
            )
        for wizard_line in wizard.line_ids:
            wizard_line.qty_to_fulfill = wanted.get(
                wizard_line.line_id.id, 0.0
            )
        wizard.action_confirm()
        return self._json(self._serialize_detail(record, 'material-request'))

    # ------------------------------------------------------------------
    # PDF
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>/pdf',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def request_pdf(self, rtype, record_id, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        config = TYPE_CONFIG.get(rtype)
        if not config or not config['report']:
            return self._error('invalid_type', _('PDF tidak tersedia.'), 404)
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        try:
            report = request.env.ref(config['report'])
        except ValueError:
            return self._error(
                'report_missing',
                _('Template PDF belum tersedia. Hubungi IT.'),
                404,
            )
        pdf_content, _report_type = request.env[
            'ir.actions.report'
        ]._render_qweb_pdf(report.report_name, res_ids=[record.id])
        filename = re.sub(r'[^A-Za-z0-9._-]+', '_', record.name or 'dokumen')
        headers = [
            ('Content-Type', 'application/pdf'),
            (
                'Content-Disposition',
                'inline; filename="%s.pdf"' % filename,
            ),
            ('Cache-Control', 'no-store'),
            ('X-Content-Type-Options', 'nosniff'),
        ]
        return request.make_response(pdf_content, headers=headers)

    @http.route(
        '/ui/api/home/requests/<string:rtype>/<int:record_id>/excel',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
    )
    @api_route
    def request_excel(self, rtype, record_id, **kwargs):
        error = self._guard(auth=True)
        if error:
            return error
        method_name = EXCEL_METHODS.get(rtype)
        if not method_name:
            return self._error('invalid_type', _('Excel tidak tersedia.'), 404)
        record, error = self._get_record(rtype, record_id)
        if error:
            return error
        action = getattr(record, method_name)()
        url = action.get('url') if isinstance(action, dict) else ''
        if not url or not url.startswith('/'):
            return self._error(
                'excel_missing',
                _('File Excel tidak dapat dibuat.'),
                500,
            )
        # Let Odoo serve the exact attachment created from the existing
        # template method. This avoids re-encoding and keeps the download
        # compatible with Odoo's own /web/content access checks.
        return request.redirect(url, 303)

    # ------------------------------------------------------------------
    # SvelteKit static frontend
    # ------------------------------------------------------------------
    def _frontend_root(self):
        return (
            Path(__file__).resolve().parent.parent / 'static' / 'home'
        ).resolve()

    def _serve_frontend(self, path):
        try:
            data = path.read_bytes()
        except OSError:
            return request.not_found()
        content_type = mimetypes.guess_type(path.name)[0] or (
            'application/octet-stream'
        )
        is_index = path.name == 'index.html'
        headers = [
            ('Content-Type', content_type),
            (
                'Cache-Control',
                'no-cache' if is_index
                else 'public, max-age=31536000, immutable',
            ),
            ('X-Content-Type-Options', 'nosniff'),
            ('Referrer-Policy', 'strict-origin-when-cross-origin'),
        ]
        return request.make_response(data, headers=headers)

    @http.route([
        '/ui/home',
        '/ui/home/',
        '/ui/home/<path:path>',
    ], type='http', auth='public', methods=['GET'], csrf=False,
        save_session=False)
    def home_frontend(self, path=None, **kwargs):
        root = self._frontend_root()
        if not root.is_dir():
            return request.not_found()

        if not path:
            return self._serve_frontend(root / 'index.html')

        relative = Path(path)
        if relative.is_absolute() or '..' in relative.parts:
            return request.not_found()

        candidate = (root / relative).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            return request.not_found()

        if candidate.is_file():
            return self._serve_frontend(candidate)

        # Do not turn missing hashed assets into the SPA shell.
        if relative.suffix:
            return request.not_found()

        return self._serve_frontend(root / 'index.html')
