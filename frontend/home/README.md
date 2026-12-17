# IT Self Service Home

SvelteKit app untuk portal `/ui/home`.

## Design system

Token, tipografi, spacing, komponen, breakpoint, dan aturan aksesibilitas
ada di [`DESIGN_SYSTEM.md`](./DESIGN_SYSTEM.md). Implementasi terdiri dari tiga
lapisan tanpa override:

- `src/app.css` — Tailwind, font Inter, token, reset, dan frame.
- `src/lib/styles/components.css` — komponen bersama.
- `src/lib/styles/pages.css` — komposisi halaman dan responsive.
- `src/lib/styles/ticket.css` — komponen khusus halaman tiket, dimuat oleh
  layout `/ticket`.

Komponen reusable berada di `src/lib/components/`.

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

Formulir internal mengarahkan ke halaman login Svelte `/ui/home/login`.
Halaman itu mengirim kredensial ke endpoint Odoo `/ui/api/home/login`; Odoo
tetap menangani autentikasi, CSRF, session, dan MFA. `/web/login` default Odoo
tetap tersedia.

## Iterasi UI tanpa build/deploy

Untuk perubahan tampilan sehari-hari, jangan build dan copy ke module Odoo.
Jalankan Vite dev server:

```bash
cd /opt/odoo/frontend/home
npm run dev:host
```

Lalu buka:

```text
http://IP-SERVER:5173/ui/home
```

Vite mem-proxy `/ui/api` dan `/web` ke Odoo, jadi login, sesi, dan API tetap
berjalan. Setiap perubahan di `src/**` langsung hot-reload tanpa restart Odoo
dan tanpa menyalin ke `static/home`.

Jika port 5173 tidak boleh terbuka ke jaringan, gunakan SSH tunnel dari
komputer lokal:

```bash
ssh -L 5173:localhost:5173 user@server
```

Lalu buka `http://localhost:5173/ui/home`.

Build + copy ke module hanya diperlukan saat akan merilis ke production
atau setelah perubahan backend/API.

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

Jika source checkout dimiliki root tetapi build dijalankan sebagai user biasa,
ubah dulu ownership folder frontend:

```bash
sudo chown -R "$(id -un)":"$(id -gn)" /opt/odoo/frontend/home
```

Lalu install dan build sebagai user tersebut:

```bash
cd /opt/odoo/frontend/home
node -v   # disarankan Node.js 20+
npm install
npm run build
```

Salin hasil build ke static module:

```bash
sudo mkdir -p /opt/odoo/addons/it_asset_home_portal/static/home
sudo rsync -a --delete \
  --exclude='.gitkeep' --exclude='.gitignore' \
  /opt/odoo/frontend/home/build/ \
  /opt/odoo/addons/it_asset_home_portal/static/home/
sudo chmod -R a+rX /opt/odoo/addons/it_asset_home_portal/static/home
```

Restart Odoo. Modul `it_asset_home_portal` menyajikan shell SPA di `/ui/home`
dan fallback route SvelteKit untuk halaman dalam.

## Routes

- `/ui/home` - menu utama publik
- `/ui/home/login` - login portal
- `/ui/home/forms/asset-request`
- `/ui/home/forms/account-request`
- `/ui/home/forms/material-request`
- `/ui/home/forms/damage-report`
- `/ui/home/forms/handover` — officer
- `/ui/home/forms/item-handover` — officer
- `/ui/home/forms/asset-return` — officer
- `/ui/home/requests`
- `/ui/home/requests/[type]/[id]`
- `/ui/home/ticket` — halaman bantuan publik
- `/ui/home/ticket/new`
- `/ui/home/ticket/track`
- `/ui/home/ticket/success`
- `/ui/home/ticket/t/[token]`

Draft dapat dibuka kembali dari halaman detail dengan `?id=<record id>` pada
form yang sesuai.

## Catatan

- Halaman tiket publik di `/ui/home/ticket` memakai shell, token, dan komponen
  yang sama tanpa login. URL lama `/ui/ticket` dialihkan oleh Odoo.
- Daftar aktivitas memakai pagination 20 dokumen per halaman, dengan filter
  jenis dan scope yang tetap diterapkan di server.
- Formulir officer aktif untuk user dengan grup `it_asset.group_it_asset_officer`.
- Detail dokumen officer menyediakan signature pad, load item pengembalian,
  approval, dan modal fulfillment material.
- Detail dokumen menyediakan unduhan Excel (tombol PDF tidak ditampilkan di `/ui/home`).
- `npm run check` dan `npm run build` harus lulus sebelum deploy.
