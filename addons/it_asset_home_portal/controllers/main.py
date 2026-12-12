# -*- coding: utf-8 -*-
import logging
import mimetypes
import re
from datetime import date, datetime, timezone
from functools import wraps
from pathlib import Path

from odoo import _, fields, http
from odoo.exceptions import AccessError, UserError, ValidationError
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
    },
    'account-request': {
        'model': 'it_asset.account_request',
        'label': 'Permintaan Akun',
        'date_field': 'request_date',
        'report': 'it_asset.action_report_account_request',
        'submittable': True,
    },
    'material-request': {
        'model': 'it_asset.material_request',
        'label': 'Permintaan Material',
        'date_field': 'request_date',
        'report': 'it_asset.action_report_material_request',
        'submittable': True,
    },
    'damage-report': {
        'model': 'it_asset.damage_report',
        'label': 'Laporan Kerusakan',
        'date_field': 'report_date',
        'report': 'it_asset.action_report_asset_damage',
        'submittable': False,
    },
}

PHASE1_TYPES = tuple(TYPE_CONFIG)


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
        if not user:
            return {
                'authenticated': False,
                'user': None,
                'employee': None,
                'is_officer': False,
                'is_manager': False,
                'csrf_token': False,
            }
        employee = self._employee(user)
        return {
            'authenticated': True,
            'user': self._user_payload(user),
            'employee': self._employee_payload(employee),
            'is_officer': self._is_officer(user),
            'is_manager': user.has_group('it_asset.group_it_asset_manager'),
            'csrf_token': request.csrf_token(),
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
            count = len(record.line_ids)
            summary = '%s item' % count
        elif rtype == 'damage-report':
            summary = record.asset_id.asset_display_name or record.asset_id.name or ''

        return {
            'type': rtype,
            'type_label': config['label'],
            'id': record.id,
            'name': record.name,
            'state': record.state,
            'state_label': self._selection_label(record, 'state'),
            'date': self._date_iso(record[config['date_field']]),
            'employee': self._employee_payload(record.employee_id),
            'department': record.department_id.name or '',
            'summary': summary,
            'created_at': self._datetime_iso(record.create_date),
        }

    def _serialize_detail(self, record, rtype):
        config = TYPE_CONFIG[rtype]
        values = {
            'type': rtype,
            'type_label': config['label'],
            'id': record.id,
            'name': record.name,
            'state': record.state,
            'state_label': self._selection_label(record, 'state'),
            'date': self._date_iso(record[config['date_field']]),
            'employee': self._employee_payload(record.employee_id),
            'department': record.department_id.name or '',
            'created_at': self._datetime_iso(record.create_date),
            'updated_at': self._datetime_iso(record.write_date),
            'can_edit': record.state == 'draft',
            'can_download_pdf': bool(config['report']),
        }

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
        else:
            raise ValidationError(_('Jenis formulir tidak dikenal.'))

        if record is None:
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
        return self._json({
            'app_name': 'IT Self Service',
            'company': request.env.company.name or 'IT Support',
            'api_base': '/ui/api/home',
            'ticket_base': '/ui/ticket',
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
            },
            'types': [
                {
                    'value': key,
                    'label': config['label'],
                    'submittable': config['submittable'],
                }
                for key, config in TYPE_CONFIG.items()
            ],
        })

    @http.route(
        '/ui/api/home/session',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
        save_session=False,
    )
    @api_route
    def session(self, **kwargs):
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
        if scope == 'all' and not self._is_officer(user):
            return self._error('forbidden', _('Akses khusus IT Officer.'), 403)

        selected_types = [rtype] if rtype != 'all' else list(PHASE1_TYPES)
        counts = {}
        all_items = []
        for key in selected_types:
            config = TYPE_CONFIG[key]
            domain = [] if scope == 'all' else self._own_domain(user)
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
        error = self._guard(auth=True, employee=True, csrf=True)
        if error:
            return error
        if rtype not in PHASE1_TYPES:
            return self._error(
                'invalid_type',
                _('Formulir ini belum tersedia di portal.'),
                400,
            )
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
        error = self._guard(auth=True, employee=True, csrf=True)
        if error:
            return error
        if rtype not in PHASE1_TYPES:
            return self._error(
                'invalid_type',
                _('Formulir ini belum tersedia di portal.'),
                400,
            )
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
        if rtype not in PHASE1_TYPES or not TYPE_CONFIG[rtype]['submittable']:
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
