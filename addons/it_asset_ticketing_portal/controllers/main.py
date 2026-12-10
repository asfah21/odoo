import logging
import mimetypes
import re
import time
from datetime import timedelta
from pathlib import Path

from markupsafe import Markup, escape

from odoo import fields, http
from odoo.http import request
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
PHONE_RE = re.compile(r'^\+?[0-9][0-9\s().-]{7,19}$')

JSON_HEADERS = {'Cache-Control': 'no-store'}


class ITAssetTicketingPortalController(http.Controller):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _json(self, data, status=200):
        return request.make_json_response(
            data, headers=JSON_HEADERS, status=status
        )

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

    def _param(self, key, default=None):
        value = request.env['ir.config_parameter'].sudo().get_param(key)
        # get_param() returns False when the key does not exist.
        if value in (None, '', False):
            return default
        return value

    def _text(self, value, max_length=None):
        if value is None:
            return ''
        text = str(value).strip()
        return text[:max_length] if max_length else text

    def _client_ip(self):
        # Cloudflare Tunnel provides the real client IP here.
        cf_ip = request.httprequest.headers.get('CF-Connecting-IP', '')
        if cf_ip:
            return cf_ip.strip()[:64]
        forwarded = request.httprequest.headers.get('X-Forwarded-For', '')
        if forwarded:
            return forwarded.split(',')[0].strip()[:64]
        return (request.httprequest.remote_addr or '')[:64]

    def _int_param(self, key, default):
        try:
            return int(self._param(key, default))
        except (TypeError, ValueError):
            return default

    def _rate_limited(self, contact, ip):
        ticket_model = request.env['it_asset.ticket'].sudo()
        since = fields.Datetime.now() - timedelta(hours=1)
        contact_limit = self._int_param(
            'it_asset_ticketing_portal.contact_limit_per_hour', 5
        )
        ip_limit = self._int_param(
            'it_asset_ticketing_portal.ip_limit_per_hour', 20
        )
        if contact and ticket_model.search_count([
            ('reporter_contact', '=', contact),
            ('create_date', '>=', since),
        ]) >= contact_limit:
            return True
        if ip and ticket_model.search_count([
            ('public_ip', '=', ip),
            ('create_date', '>=', since),
        ]) >= ip_limit:
            return True
        return False

    def _validate_contact(self, contact_type, contact):
        if contact_type == 'email':
            return bool(EMAIL_RE.match(contact))
        if contact_type == 'whatsapp':
            return bool(PHONE_RE.match(contact))
        return False

    def _find_category(self, code):
        category_model = request.env['it_asset.ticket.category'].sudo()
        category = category_model.browse()
        if code:
            category = category_model.search([
                ('code', '=', code),
                ('public_visible', '=', True),
                ('active', '=', True),
            ], limit=1)
        if not category:
            category = category_model.search([
                ('code', '=', 'other'),
                ('public_visible', '=', True),
                ('active', '=', True),
            ], limit=1)
        if not category:
            category = category_model.search([
                ('public_visible', '=', True),
                ('active', '=', True),
            ], order='sequence, id', limit=1)
        return category

    def _frontend_root(self):
        return (
            Path(__file__).resolve().parent.parent / 'static' / 'helpdesk'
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

    def _public_response(self, ticket):
        return {
            'ticket_code': ticket.name,
            'tracking_token': ticket.public_token,
            'tracking_url': ticket.public_tracking_url,
            'subject': ticket.subject,
            'status': ticket.get_public_payload()['status'],
            'estimated_response_hours': (
                ticket.sla_id.response_hours if ticket.sla_id else False
            ),
        }

    # ------------------------------------------------------------------
    # Config
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/helpdesk/config',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
        save_session=False,
    )
    def config(self, **kwargs):
        categories = request.env['it_asset.ticket.category'].sudo().search([
            ('public_visible', '=', True),
            ('active', '=', True),
        ], order='sequence, id')
        return self._json({
            'company': request.env.company.name or 'IT Support',
            'categories': [{
                'code': category.code or str(category.id),
                'name': category.name,
                'description': html2plaintext(category.description or '').strip(),
            } for category in categories],
            'contact_types': [
                {'value': 'email', 'label': 'Email'},
                {'value': 'whatsapp', 'label': 'WhatsApp'},
            ],
            'limits': {
                'name_max': 80,
                'contact_max': 120,
                'message_min': 10,
                'message_max': 5000,
            },
        })

    # ------------------------------------------------------------------
    # SvelteKit static frontend (served by Odoo, no separate Nginx)
    # ------------------------------------------------------------------
    @http.route([
        '/ui/ticket',
        '/ui/ticket/',
        '/ui/ticket/<path:path>',
    ], type='http', auth='public', methods=['GET'], csrf=False,
        save_session=False)
    def ticket_frontend(self, path=None, **kwargs):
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

        # SPA fallback for /ui/ticket/new, /track, /t/<token>, etc.
        return self._serve_frontend(root / 'index.html')

    # ------------------------------------------------------------------
    # Create a public ticket
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/helpdesk/tickets',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
        save_session=False,
    )
    def create_ticket(self, **kwargs):
        payload = self._payload()
        if payload is None:
            return self._error(
                'invalid_json', 'Format permintaan tidak valid.', 400
            )

        # Honeypot and simple time trap.
        if payload.get('website'):
            return self._error('invalid_request', 'Permintaan tidak valid.', 400)
        started_at = payload.get('form_started_at')
        if started_at:
            try:
                elapsed_ms = time.time() * 1000 - float(started_at)
                if 0 <= elapsed_ms < 1200:
                    return self._error(
                        'invalid_request', 'Permintaan tidak valid.', 400
                    )
            except (TypeError, ValueError):
                pass

        name = self._text(payload.get('name'), 80)
        contact_type = self._text(payload.get('contact_type'), 20) or 'email'
        contact = self._text(payload.get('contact'), 120)
        message = self._text(payload.get('message'))
        category_code = self._text(payload.get('category'), 32)
        location = self._text(payload.get('location'), 120)
        asset_tag = self._text(payload.get('asset_tag'), 80)

        if len(name) < 2:
            return self._error(
                'invalid_name', 'Nama minimal 2 karakter.', 400
            )
        if contact_type not in ('email', 'whatsapp'):
            return self._error(
                'invalid_contact_type', 'Jenis kontak tidak valid.', 400
            )
        if contact_type == 'email':
            contact = contact.lower()
        else:
            contact = re.sub(r'[^\d+]', '', contact)
        if not self._validate_contact(contact_type, contact):
            return self._error(
                'invalid_contact',
                'Email atau nomor WhatsApp tidak valid.',
                400,
            )
        if len(message) < 10:
            return self._error(
                'invalid_message', 'Ceritakan masalah minimal 10 karakter.', 400
            )
        if len(message) > 5000:
            return self._error(
                'message_too_long', 'Cerita masalah terlalu panjang.', 400
            )

        ip = self._client_ip()
        if self._rate_limited(contact, ip):
            return self._error(
                'rate_limited',
                'Terlalu banyak tiket dalam waktu singkat. Coba lagi nanti.',
                429,
            )

        category = self._find_category(category_code)
        if not category:
            return self._error(
                'no_category',
                'Kategori tiket belum tersedia. Hubungi IT.',
                503,
            )

        # Public requesters are unverified guests; do not link the ticket to
        # an hr.employee based only on an email address they typed.
        asset = request.env['it_asset.asset'].sudo().browse()
        if asset_tag:
            asset = request.env['it_asset.asset'].sudo().search([
                ('asset_tag', '=ilike', asset_tag),
            ], limit=1)
        first_line = message.splitlines()[0].strip()
        subject = (first_line[:80] or 'Tiket Baru')
        safe_message = str(escape(message)).replace('\n', '<br/>')
        description = Markup('<p>%s</p>') % Markup(safe_message)
        if location:
            description += Markup('<p><b>Lokasi:</b> %s</p>') % escape(location)
        if asset_tag:
            description += Markup('<p><b>Asset tag:</b> %s</p>') % escape(asset_tag)

        vals = {
            'subject': subject,
            'description': description,
            'ticket_type': category.default_ticket_type or 'incident',
            'category_id': category.id,
            'priority': 'medium',
            'channel': 'public_web',
            'company_id': request.env.company.id,
            'reported_by_id': False,
            'asset_id': asset.id if asset else False,
            'location_detail': location or False,
            'reporter_name': name,
            'reporter_contact': contact,
            'contact_type': contact_type,
            'is_public_submission': True,
            'public_ip': ip,
            'public_user_agent': (
                request.httprequest.headers.get('User-Agent', '')[:250]
            ),
        }

        try:
            ticket = request.env['it_asset.ticket'].sudo().with_context(
                skip_ticket_reporter_default=True,
            ).create(vals)
        except Exception:
            _logger.exception('Could not create public helpdesk ticket')
            return self._error(
                'server_error',
                'Tiket belum bisa dibuat. Silakan coba lagi.',
                500,
            )

        ticket._send_public_ack()
        ticket._notify_it_team()
        return self._json(self._public_response(ticket), status=201)

    # ------------------------------------------------------------------
    # Track a ticket by token
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/helpdesk/tickets/<string:token>',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False,
        save_session=False,
    )
    def track_ticket(self, token, **kwargs):
        if not token or len(token) < 16:
            return self._error('not_found', 'Tiket tidak ditemukan.', 404)
        ticket = request.env['it_asset.ticket'].sudo().search([
            ('public_token', '=', token),
            ('is_public_submission', '=', True),
        ], limit=1)
        if not ticket:
            return self._error('not_found', 'Tiket tidak ditemukan.', 404)
        return self._json(ticket.get_public_payload())

    # ------------------------------------------------------------------
    # Look up a ticket by code + contact
    # ------------------------------------------------------------------
    @http.route(
        '/ui/api/helpdesk/lookup',
        type='http',
        auth='public',
        methods=['POST'],
        csrf=False,
        save_session=False,
    )
    def lookup_ticket(self, **kwargs):
        payload = self._payload()
        if payload is None:
            return self._error(
                'invalid_json', 'Format permintaan tidak valid.', 400
            )
        code = self._text(payload.get('ticket_code'), 120)
        contact = self._text(payload.get('contact'), 120)
        if not code or not contact:
            return self._error(
                'invalid_request',
                'Nomor tiket dan kontak wajib diisi.',
                400,
            )
        if '@' in contact:
            contact = contact.lower()
        else:
            contact = re.sub(r'[^\d+]', '', contact)
        ticket = request.env['it_asset.ticket'].sudo().search([
            ('name', '=ilike', code),
            ('reporter_contact', '=ilike', contact),
            ('is_public_submission', '=', True),
        ], limit=1)
        if not ticket:
            return self._error('not_found', 'Tiket tidak ditemukan.', 404)
        return self._json(self._public_response(ticket))
