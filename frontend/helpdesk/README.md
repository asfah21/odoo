# IT Helpdesk Portal

Frontend publik untuk `it_asset.ticket`, dibuat dengan SvelteKit + Tailwind.
Tidak memakai layout/template Odoo.

## Design system

Aplikasi ini memakai sistem visual yang sama dengan portal `/ui/home`:
Inter, palet hijau GSI, kontrol 42px, kartu ber-border tipis, dan satu set
komponen bersama. Implementasinya:

- `src/app.css` — Tailwind, font Inter, token, reset, dan frame.
- `src/lib/styles/components.css` — komponen bersama.
- `src/lib/styles/pages.css` — komposisi halaman dan responsive.

Dokumen acuan lengkap ada di [`../home/DESIGN_SYSTEM.md`](../home/DESIGN_SYSTEM.md).

## Requirements

- Node.js 20+
- Odoo 18 dengan module `it_asset_ticketing_portal`

## Development

```bash
npm install
cp .env.example .env
npm run dev
```

Default dev URL: `http://localhost:5173/ui/ticket`.

Vite mem-proxy `/ui/api` ke Odoo:

```text
ODOO_URL=http://localhost:8069
```

Jadi saat development tidak perlu konfigurasi CORS.

Saat development, set parameter Odoo berikut agar link tracking mengarah
ke frontend lokal:

```python
env['ir.config_parameter'].sudo().set_param(
    'it_asset_ticketing_portal.frontend_url',
    'http://localhost:5173/ui/ticket',
)
```

## Build

Default build sudah memakai base path `/ui/ticket`:

```bash
npm run build
```

Hasil build ada di `build/`.

Jika suatu saat ingin ditempatkan di root domain:

```bash
BASE_PATH= npm run build
```

## Production tanpa Nginx (Cloudflare Tunnel → Odoo)

Ini mode yang dipakai jika domain langsung diarahkan ke Odoo lewat
Cloudflare Tunnel.

Build:

```bash
npm run build
```

Copy hasil build ke static module Odoo:

```bash
sudo mkdir -p /opt/odoo/addons/it_asset_ticketing_portal/static/helpdesk
sudo rsync -a --delete /opt/odoo/frontend/helpdesk/build/ \
  /opt/odoo/addons/it_asset_ticketing_portal/static/helpdesk/
sudo chmod -R a+rX /opt/odoo/addons/it_asset_ticketing_portal/static/helpdesk
```

Lalu restart Odoo:

```bash
docker compose restart odoo
```

Tidak perlu mengubah Cloudflare Tunnel, karena semuanya tetap di port 8069:

- Frontend: `https://odoo.db-ku.com/ui/ticket`
- API: `https://odoo.db-ku.com/ui/api/helpdesk`

## Alternatif: Production dengan Nginx

Deploy isi `build/` ke:

```text
/var/www/helpdesk/ui/ticket/
```

Tambahkan location berikut ke server block `odoo.db-ku.com` yang sudah ada,
sebelum location Odoo utama:

```nginx
location = /ui/ticket {
    return 301 /ui/ticket/;
}

location /ui/ticket/ {
    root /var/www/helpdesk;
    try_files $uri $uri/ /ui/ticket/index.html;
}

location /ui/api/helpdesk {
    proxy_pass http://127.0.0.1:8069;
    proxy_http_version 1.1;
    proxy_set_header Host odoo.db-ku.com;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 60s;
}
```

Frontend dan API satu origin, jadi tidak perlu CORS.

## Odoo configuration

Setelah module `it_asset_ticketing_portal` di-install, atur:

```python
env['ir.config_parameter'].sudo().set_param(
    'it_asset_ticketing_portal.frontend_url',
    'https://odoo.db-ku.com/ui/ticket',
)
env['ir.config_parameter'].sudo().set_param(
    'it_asset_ticketing_portal.notify_email',
    'it@domain.com',
)
env.cr.commit()
```

- `frontend_url` dipakai untuk link tracking di email dan API.
- `notify_email` opsional. Jika kosong, notifikasi dikirim ke user group
  `IT Ticketing / Agent` yang punya email.
- Rate limit default: 5 tiket/kontak/jam dan 20 tiket/IP/jam.
  Bisa diubah lewat:
  - `it_asset_ticketing_portal.contact_limit_per_hour`
  - `it_asset_ticketing_portal.ip_limit_per_hour`

## Kategori publik

Kategori standar otomatis diaktifkan saat module pertama kali di-install.
Untuk mengatur ulang, buka:

**IT Asset → Ticketing → Configuration → Categories**

Aktifkan/nonaktifkan **Show on Public Portal**.

## Email

Auto-reply memakai template:

`IT Helpdesk - Public Ticket Acknowledgement`

Pastikan outgoing mail server Odoo sudah dikonfigurasi. Jika email gagal,
tiket tetap dibuat dan link tracking tetap ditampilkan di halaman sukses.

## API

- `GET /ui/api/helpdesk/config`
- `POST /ui/api/helpdesk/tickets`
- `GET /ui/api/helpdesk/tickets/{token}`
- `POST /ui/api/helpdesk/lookup`
