def post_init_hook(env):
    """Publish the standard helpdesk categories on first installation."""
    codes = [
        'hardware',
        'software',
        'network',
        'account',
        'email',
        'printer',
        'other',
    ]
    categories = env['it_asset.ticket.category'].search([
        ('code', 'in', codes),
    ])
    if categories:
        categories.write({'public_visible': True})
