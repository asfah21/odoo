# -*- coding: utf-8 -*-
"""Remove the former custom Odoo login views.

The Svelte login at /ui/home/login is now the portal entry point, while
/web/login must stay in its default Odoo presentation.
"""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    names = (
        'login_layout_it_home_portal',
        'login_form_it_home_portal',
    )
    for name in names:
        data = env['ir.model.data'].search([
            ('module', '=', 'it_asset_home_portal'),
            ('name', '=', name),
        ], limit=1)
        if not data:
            continue

        record = env[data.model].browse(data.res_id).exists()
        try:
            if record and 'active' in record._fields:
                record.write({'active': False})
            data.unlink()
        except Exception:
            _logger.exception(
                'Could not remove legacy IT portal login view %s', name
            )
