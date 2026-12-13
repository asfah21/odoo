# IT Asset Ticketing Portal API

Public JSON API for the IT helpdesk ticket form.

The public frontend lives in `frontend/home` and is served at `/ui/home/ticket`
by `it_asset_home_portal`. The former `/ui/ticket` app has been retired;
Odoo redirects `/ui/ticket/*` to the new route so old tracking links keep
working. This module now only exposes the API and the legacy redirect.

## Install

Restart Odoo after deploying Python files, then run:

```bash
odoo-bin -d <db> -u it_asset -i it_asset_ticketing_portal --stop-after-init
```

If the module is already installed, upgrade it so the tracking URL migration
runs:

```bash
odoo-bin -d <db> -u it_asset,it_asset_ticketing_portal --stop-after-init
```

## Configuration

System Parameters:

- `it_asset_ticketing_portal.frontend_url`
  Example: `https://odoo.db-ku.com/ui/home/ticket`
  Used to build tracking links in emails and API responses.
- `it_asset_ticketing_portal.notify_email`
  Optional comma-separated internal notification recipients.
- `it_asset_ticketing_portal.contact_limit_per_hour` (default `5`)
- `it_asset_ticketing_portal.ip_limit_per_hour` (default `20`)

If `frontend_url` is empty, the API falls back to
`web.base.url + /ui/home/ticket`. A stored value ending in `/ui/ticket` is
normalized to `/ui/home/ticket`.

## Deploying the merged frontend

Build and publish the frontend with `it_asset_home_portal` (see
`frontend/home/README.md`). Do not deploy a separate helpdesk build. If an
existing Nginx location or reverse proxy still serves `/ui/ticket` from
`static/helpdesk`, remove it so Odoo can perform the redirect.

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
