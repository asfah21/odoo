import logging
import secrets

from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)


class ITAssetTicket(models.Model):
    _inherit = 'it_asset.ticket'

    channel = fields.Selection(
        selection_add=[('public_web', 'Public Web')],
        ondelete={'public_web': 'set default'},
    )
    reporter_name = fields.Char(
        string='Public Reporter Name',
        size=120,
        readonly=True,
        copy=False,
    )
    reporter_contact = fields.Char(
        string='Public Reporter Contact',
        size=120,
        readonly=True,
        copy=False,
        index=True,
    )
    contact_type = fields.Selection(
        [('email', 'Email'), ('whatsapp', 'WhatsApp')],
        string='Contact Type',
        default='email',
        readonly=True,
        copy=False,
    )
    is_public_submission = fields.Boolean(
        string='Public Submission',
        default=False,
        readonly=True,
        copy=False,
        index=True,
    )
    public_token = fields.Char(
        string='Public Tracking Token',
        size=96,
        readonly=True,
        copy=False,
        index=True,
    )
    public_ip = fields.Char(
        string='Public IP',
        size=64,
        readonly=True,
        copy=False,
        index=True,
    )
    public_user_agent = fields.Char(
        string='Public User Agent',
        size=250,
        readonly=True,
        copy=False,
    )
    public_tracking_url = fields.Char(
        string='Public Tracking URL',
        compute='_compute_public_tracking_url',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('is_public_submission') and not vals.get('public_token'):
                vals['public_token'] = secrets.token_urlsafe(32)
        return super().create(vals_list)

    @api.depends('public_token')
    def _compute_public_tracking_url(self):
        params = self.env['ir.config_parameter'].sudo()
        base = params.get_param('it_asset_ticketing_portal.frontend_url') or ''
        if not base:
            web_base = (params.get_param('web.base.url') or '').rstrip('/')
            base = f'{web_base}/ui/home/ticket'
        base = base.rstrip('/')
        # Normalize installs that still point at the retired /ui/ticket app.
        legacy = '/ui/ticket'
        if base.endswith(legacy):
            base = f'{base[:-len(legacy)]}/ui/home/ticket'
        for ticket in self:
            ticket.public_tracking_url = (
                f'{base}/t/{ticket.public_token}'
                if ticket.public_token else False
            )

    def _send_public_ack(self):
        """Send the acknowledgement email without blocking ticket creation."""
        self.ensure_one()
        if self.contact_type != 'email' or not self.reporter_contact:
            return
        template = self.env.ref(
            'it_asset_ticketing_portal.mail_template_public_ack',
            raise_if_not_found=False,
        )
        if not template:
            return
        try:
            template.sudo().send_mail(self.id, force_send=True)
        except Exception:
            _logger.exception('Could not send public ticket acknowledgement')

    def _notify_it_team(self):
        """Notify the IT ticket agents about a new public ticket."""
        self.ensure_one()
        params = self.env['ir.config_parameter'].sudo()
        raw_emails = params.get_param(
            'it_asset_ticketing_portal.notify_email'
        ) or ''
        emails = [email.strip() for email in raw_emails.split(',') if email.strip()]
        if not emails:
            group = self.env.ref(
                'it_asset.group_it_ticket_agent', raise_if_not_found=False
            )
            if group:
                users = self.env['res.users'].sudo().search([
                    ('groups_id', 'in', group.id),
                    ('active', '=', True),
                ])
                emails = [email for email in users.mapped('email') if email]
        if not emails:
            return
        tracking_url = self.public_tracking_url or ''
        body = Markup(
            '<p><b>Tiket publik baru</b></p>'
            '<p><b>%s</b><br/>%s<br/>Kategori: %s<br/>Kontak: %s</p>'
            '<p><a href="%s">Buka halaman tracking</a></p>'
        ) % (
            escape(self.name or ''),
            escape(self.subject or ''),
            escape(self.category_id.name or '-'),
            escape(self.reporter_contact or '-'),
            escape(tracking_url or '#'),
        )
        try:
            self.env['mail.mail'].sudo().create({
                'subject': f'[Tiket Publik] {self.name} - {self.subject}',
                'body_html': body,
                'email_to': ','.join(emails),
                'email_from': self.company_id.email or None,
                'auto_delete': True,
            }).send()
        except Exception:
            _logger.exception('Could not notify IT team about public ticket')

    def get_public_payload(self):
        """Return only the fields that may be exposed on the public page."""
        self.ensure_one()

        def iso(value):
            return value.strftime('%Y-%m-%dT%H:%M:%SZ') if value else False

        status_labels = {
            'new': 'Baru',
            'assigned': 'Ditugaskan',
            'in_progress': 'Sedang Diproses',
            'pending': 'Menunggu',
            'resolved': 'Selesai',
            'closed': 'Ditutup',
            'cancelled': 'Dibatalkan',
        }
        status_label = status_labels.get(
            self.state,
            dict(self._fields['state'].selection).get(self.state, self.state),
        )
        resolution = False
        if self.state in ('resolved', 'closed'):
            resolution = html2plaintext(self.resolution or '').strip()

        events = []

        def add_event(value, label):
            if value:
                events.append({'at': iso(value), 'label': label})

        add_event(self.create_date, 'Tiket dibuat')
        add_event(self.assigned_date, 'Ditugaskan ke tim IT')
        add_event(self.first_response_date, 'Respons pertama dari tim IT')
        add_event(self.resolved_date, 'Tiket diselesaikan')
        add_event(self.closed_date, 'Tiket ditutup')
        events.sort(key=lambda event: event['at'])

        return {
            'ticket_code': self.name,
            'subject': self.subject,
            'status': status_label,
            'status_code': self.state,
            'category': self.category_id.name or False,
            'created_at': iso(self.create_date),
            'updated_at': iso(self.write_date),
            'response_deadline': iso(self.response_deadline),
            'resolution_deadline': iso(self.resolution_deadline),
            'resolved_at': iso(self.resolved_date),
            'resolution': resolution or False,
            'timeline': events,
        }
