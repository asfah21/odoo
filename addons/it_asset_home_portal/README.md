# IT Asset Home Portal

Portal mandiri IT untuk karyawan, disajikan di `/ui/home`.

Modul ini bergantung pada `it_asset` dan menyediakan:

- halaman publik `/ui/home`
- sesi Odoo dan CSRF untuk formulir internal
- API JSON `/ui/api/home/*`
- empat formulir karyawan: permintaan aset, permintaan akun, permintaan
  material, dan laporan kerusakan
- riwayat, detail, draft, submit, dan PDF untuk formulir tersebut

Formulir Handover, Item Handover, dan Asset Return adalah fase berikutnya.
Ticket publik tetap berada di aplikasi `it_asset_ticketing_portal` dan tidak
diubah oleh modul ini.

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

## Build frontend

```bash
cd frontend/home
npm install
npm run build
```

Salin hasil build ke static module:

```bash
sudo mkdir -p /opt/odoo/addons/it_asset_home_portal/static/home
sudo rsync -a --delete /opt/odoo/frontend/home/build/ \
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

Vite mem-proxy `/ui/api` dan `/web` ke Odoo (`ODOO_URL`, default
`http://localhost:8069`). Login memakai halaman Odoo, jadi tidak ada form
password terpisah.

## Access model

- `/ui/home` dan `/ui/ticket` publik.
- Formulir internal memerlukan sesi Odoo.
- Redirect login: `/web/login?redirect=/ui/home/forms/<form>`.
- Logout: `/web/session/logout?redirect=/ui/home`.
- Nama pemohon diambil dari `request.env.user.employee_id`; tidak ada dropdown
  karyawan bebas untuk form karyawan.
- Officer memakai grup `it_asset.group_it_asset_officer`.

## API

Semua endpoint memakai prefix `/ui/api/home`.

| Method | Path | Keterangan |
| --- | --- | --- |
| GET | `/session` | Status sesi, employee, role, CSRF token |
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
| GET | `/requests/<type>/<id>/pdf` | Unduh PDF |

`type` yang tersedia di fase 1:

- `asset-request`
- `account-request`
- `material-request`
- `damage-report`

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

## Batasan fase 1

- Formulir officer (Handover, Item Handover, Asset Return) belum diaktifkan.
- Export Excel belum diekspos ke portal.
- Baris material yang sudah tersimpan tidak dapat dihapus dari portal karena
  ACL `unlink` karyawan memang tidak diberikan; baris baru bisa dihapus sebelum
  disimpan.
- Verifikasi runtime penuh memerlukan instance Odoo 18 dan wkhtmltopdf.
