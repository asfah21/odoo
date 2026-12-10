from odoo import models, _
from odoo.exceptions import AccessError


class ITAssetSecurityMixin(models.AbstractModel):
    """Shared server-side group checks for IT Asset workflow actions."""

    _name = 'it_asset.security.mixin'
    _description = 'IT Asset Security Helpers'

    def _is_asset_officer(self):
        return self.env.user.has_group('it_asset.group_it_asset_officer')

    def _check_asset_officer(self):
        if not self._is_asset_officer():
            raise AccessError(
                _("Only IT Asset Officers can perform this action.")
            )

    def _check_asset_manager(self):
        if not self.env.user.has_group('it_asset.group_it_asset_manager'):
            raise AccessError(
                _("Only IT Asset Managers can perform this action.")
            )
