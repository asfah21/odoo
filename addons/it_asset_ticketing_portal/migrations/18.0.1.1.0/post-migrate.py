def migrate(cr, version):
    """Point tracking links at the merged /ui/home/ticket frontend."""
    if not version:
        return

    key = 'it_asset_ticketing_portal.frontend_url'
    cr.execute(
        "SELECT value FROM ir_config_parameter WHERE key = %s",
        (key,),
    )
    row = cr.fetchone()
    if not row or not row[0]:
        return

    value = row[0].strip().rstrip('/')
    legacy = '/ui/ticket'
    if not value.endswith(legacy):
        return

    cr.execute(
        "UPDATE ir_config_parameter SET value = %s WHERE key = %s",
        (f'{value[:-len(legacy)]}/ui/home/ticket', key),
    )
