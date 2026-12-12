# IT Self Service Home

SvelteKit app untuk portal `/ui/home`.

## Development

```bash
npm install
cp .env.example .env
npm run dev
```

Buka `http://localhost:5173/ui/home`.

Vite mem-proxy:

- `/ui/api` → Odoo (`ODOO_URL`, default `http://localhost:8069`)
- `/web` → Odoo, agar login/logout Odoo bekerja saat development
- `/ui/ticket` → Odoo, agar tombol tiket menuju aplikasi helpdesk publik

Tidak ada halaman password sendiri. Formulir internal mengarahkan ke
`/web/login?redirect=...` dan kembali ke halaman yang diminta.

## Build

Default base path adalah `/ui/home`:

```bash
npm run build
```

Hasil ada di `build/`. Untuk root domain:

```bash
BASE_PATH= npm run build
```

## Deploy ke Odoo

```bash
sudo mkdir -p /opt/odoo/addons/it_asset_home_portal/static/home
sudo rsync -a --delete /opt/odoo/frontend/home/build/ \
  /opt/odoo/addons/it_asset_home_portal/static/home/
sudo chmod -R a+rX /opt/odoo/addons/it_asset_home_portal/static/home
```

Restart Odoo. Modul `it_asset_home_portal` menyajikan shell SPA di `/ui/home`
dan fallback route SvelteKit untuk halaman dalam.

## Routes

- `/ui/home` — menu utama publik
- `/ui/home/forms/asset-request`
- `/ui/home/forms/account-request`
- `/ui/home/forms/material-request`
- `/ui/home/forms/damage-report`
- `/ui/home/requests`
- `/ui/home/requests/[type]/[id]`

Draft dapat dibuka kembali dari halaman detail dengan `?id=<record id>` pada
form yang sesuai.

## Catatan

- Ticket publik tetap di `/ui/ticket` dan tidak diubah.
- Formulir officer belum aktif; kartu menu ditampilkan sebagai “Segera”.
- `npm run check` dan `npm run build` harus lulus sebelum deploy.
