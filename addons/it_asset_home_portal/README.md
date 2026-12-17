# IT Asset Home Portal

Portal mandiri IT untuk karyawan, disajikan di `/ui/home`.

Modul ini bergantung pada `it_asset` dan menyediakan:

- halaman publik `/ui/home`
- halaman tiket publik `/ui/home/ticket` (buat, lacak, dan status tiket)
- sesi Odoo dan CSRF untuk formulir internal
- API JSON `/ui/api/home/*`
- empat formulir karyawan: permintaan aset, permintaan akun, permintaan
  material, dan laporan kerusakan
- formulir officer: Handover Aset, Serah Terima Item, dan Pengembalian Aset
- riwayat, detail, draft, submit, signature, approval action, fulfillment,
  PDF, dan Excel
- login Svelte khusus portal di `/ui/home/login`

Halaman tiket publik kini menjadi bagian dari portal ini di
`/ui/home/ticket`; API tiket tetap disediakan oleh `it_asset_ticketing_portal`.
URL lama `/ui/ticket` dialihkan ke lokasi baru.

## Login page

- `/ui/home/login` adalah halaman login Svelte untuk portal.
- `/web/login` tetap menjadi halaman login Odoo default dan tidak diubah.
- Form Svelte mengirim POST ke `/ui/api/home/login` dengan CSRF token.
- Endpoint Odoo memakai `request.session.authenticate()` dan
  `_get_login_redirect_url()`, sehingga password, MFA/2FA, dan session rotation
  tetap ditangani Odoo.
- Password tidak disimpan di browser/localStorage dan tidak dicatat di log.
- Redirect hanya diizinkan ke path `/ui/home...`.

## Install

```bash
odoo-bin -d <db> -u it_asset -i it_asset_home_portal --stop-after-init
```

Jika kedua modul sudah terpasang:

```bash
odoo-bin -d <db> -u it_asset,it_asset_home_portal --stop-after-init
```

Upgrade `it_asset` diperlukan karena modul ini memakai report PDF baru untuk
Material Request (`it_asset.action_report_material_request`).

Setelah mengubah route login/backend atau asset frontend, upgrade modul dan
restart Odoo. Migration `18.0.1.2.0` menonaktifkan view login theme lama
otomatis saat upgrade.

## Build frontend

Jika folder frontend dimiliki root, ubah ownership-nya dulu agar `npm install`
tidak gagal `EACCES`:

```bash
sudo chown -R "$(id -un)":"$(id -gn)" /opt/odoo/frontend/home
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

Restart Odoo setelah menyalin build.

## Development

```bash
cd frontend/home
cp .env.example .env
npm run dev
```

Default: `http://localhost:5173/ui/home`.

Untuk mengakses dari mesin lain di jaringan server:

```bash
npm run dev:host
# buka http://IP-SERVER:5173/ui/home
```

Vite mem-proxy `/ui/api` dan `/web` ke Odoo (`ODOO_URL`, default
`http://localhost:8069`). Login portal memakai `/ui/home/login` (Svelte) yang
memanggil endpoint autentikasi Odoo. Perubahan UI langsung hot-reload tanpa
build/copy ke `static/home`; build hanya diperlukan saat release production.

## Access model

- `/ui/home` dan `/ui/home/ticket` publik; `/ui/ticket` dialihkan ke
  `/ui/home/ticket`.
- Formulir internal memerlukan sesi Odoo.
- Redirect login: `/ui/home/login?redirect=/ui/home/forms/<form>`.
- Login default Odoo tetap di `/web/login`.
- Logout: `/web/session/logout?redirect=/ui/home`.
- Nama pemohon diambil dari `request.env.user.employee_id`; tidak ada dropdown
  karyawan bebas untuk form karyawan.
- Officer memakai grup `it_asset.group_it_asset_officer`.

## API

Semua endpoint memakai prefix `/ui/api/home`.

| Method | Path | Keterangan |
| --- | --- | --- |
| GET | `/session` | Status sesi, employee, role, CSRF token, database |
| POST | `/login` | Login portal, meneruskan autentikasi ke Odoo |
| GET | `/config` | Pilihan form, perusahaan, batas input |
| GET | `/lookups/categories?q=` | Cari kategori aset |
| GET | `/lookups/assets?q=&scope=own` | Cari aset milik user |
| GET | `/lookups/consumables?q=` | Cari consumable (officer) |
| GET | `/lookups/employees?q=` | Cari karyawan (officer) |
| GET | `/requests?type=all&limit=20` | Riwayat dokumen milik user |
| GET | `/requests/<type>/<id>` | Detail dokumen |
| POST | `/requests/<type>` | Buat dokumen |
| PATCH/PUT | `/requests/<type>/<id>` | Ubah draft |
| POST | `/requests/<type>/<id>/submit` | Kirim draft |
| POST | `/requests/<type>/<id>/sign` | Tanda tangan handover/return |
| POST | `/requests/<type>/<id>/action` | Approve/reject/confirm/resolve |
| POST | `/requests/asset-return/<id>/load-items` | Muat aset/aksesori aktif |
| POST | `/requests/asset-return/<id>/lines` | Simpan kondisi/catatan item |
| POST | `/requests/material-request/<id>/fulfill` | Fulfillment material |
| GET | `/requests/<type>/<id>/pdf` | Unduh PDF |
| GET | `/requests/<type>/<id>/excel` | Unduh Excel |

`type` yang tersedia:

- `asset-request`
- `account-request`
- `material-request`
- `damage-report`
- `handover` (officer)
- `item-handover` (officer)
- `asset-return` (officer)

### CSRF

Endpoint GET tidak memerlukan token. Endpoint POST/PATCH/PUT memerlukan header
`X-CSRF-Token` yang nilainya berasal dari `GET /session` (`csrf_token`).
Token divalidasi dengan `request.validate_csrf()`.

### Error JSON

Semua error API mengembalikan bentuk berikut:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Pesan untuk pengguna"
  }
}
```

Status yang dipakai: `400` validasi, `401` belum login, `403` akses/CSRF,
`404` dokumen tidak ditemukan, `500` kesalahan server.

## Batasan saat ini

- Excel memakai template dan method existing di
  `addons/it_asset/static/excel_templates/`; endpoint mengarahkan browser ke
  attachment `/web/content/...` yang dihasilkan method tersebut. Asset Return
  memakai `asset_return_template.xlsx` dan menambah baris item secara dinamis
  bila jumlah item melebihi blok 17 baris template.
- Baris material/aksesori/item yang sudah tersimpan tidak dapat dihapus dari
  portal karena ACL `unlink` karyawan/officer memang tidak diberikan; baris
  baru bisa dihapus sebelum disimpan.
- Asset Return memuat aset aktif dan aksesori sumber. Penambahan consumable
  manual dari portal belum disediakan; gunakan smart button/Item Handover atau
  backend Odoo untuk consumable.
- Signature disimpan sebagai binary base64 pada field signature yang sudah ada.
- Verifikasi runtime penuh memerlukan instance Odoo 18 dan wkhtmltopdf.
