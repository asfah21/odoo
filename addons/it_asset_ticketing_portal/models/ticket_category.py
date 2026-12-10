from odoo import fields, models


class ITAssetTicketCategory(models.Model):
    _inherit = 'it_asset.ticket.category'

    public_visible = fields.Boolean(
        string='Show on Public Portal',
        default=False,
        help='When enabled, this category is available in the public ticket form.',
    )
