# IT Asset Ticketing Portal API

Public JSON API for the IT helpdesk ticket form.

The frontend lives in `frontend/helpdesk` and is intentionally not rendered
through Odoo Website templates. Odoo serves the prebuilt SvelteKit files from
`static/helpdesk` at `/ui/ticket`; a separate Nginx is optional.

## Install

Restart Odoo after deploying Python files, then run:

```bash
odoo-bin -d <db> -u it_asset -i it_asset_ticketing_portal --stop-after-init
```

If the module is already installed:

```bash
odoo-bin -d <db> -u it_asset,it_asset_ticketing_portal --stop-after-init
```

## Configuration

System Parameters:

- `it_asset_ticketing_portal.frontend_url`
  Example: `https://odoo.db-ku.com/ui/ticket`
  Used to build tracking links in emails and API responses.
- `it_asset_ticketing_portal.notify_email`
  Optional comma-separated internal notification recipients.
- `it_asset_ticketing_portal.contact_limit_per_hour` (default `5`)
- `it_asset_ticketing_portal.ip_limit_per_hour` (default `20`)

If `frontend_url` is empty, the API falls back to
`web.base.url + /ui/ticket`.

## Public categories

The standard ticket categories are published on first install. Manage the
**Show on Public Portal** flag from the ticket category form.

## Security notes

- Public requests are created with `sudo()`, but only whitelisted fields are
  accepted.
- Internal workflow fields (`state`, `assigned_to_id`, `sla_id`, etc.) are never
  accepted from the public API.
- Honeypot, minimum submit time, contact/IP rate limits, and length validation
  are applied server-side.
- Tracking uses an unguessable token and only returns public-safe fields.
- Internal chatter/notes are not exposed.
