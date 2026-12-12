<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import SearchSelect from '$lib/components/SearchSelect.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getRequest,
        updateRequest,
        type Employee,
        type LookupOption,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { todayIso } from '$lib/format';

    let loading = true;
    let notOfficer = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let recordId: number | null = null;
    let returnDate = todayIso();
    let notes = '';
    let sender: LookupOption | null = null;
    let receiver: LookupOption | null = null;

    function employeeOption(employee: Employee | null | undefined): LookupOption | null {
        if (!employee) return null;
        return {
            id: employee.id,
            label: employee.name,
            sublabel: [employee.department, employee.job_title].filter(Boolean).join(' • '),
        };
    }

    onMount(async () => {
        const state = await requireSession();
        if (!state.authenticated) return;
        if (!state.is_officer) {
            notOfficer = true;
            loading = false;
            return;
        }
        try {
            if (state.employee) {
                sender = employeeOption(state.employee);
                receiver = employeeOption(state.employee);
            }
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('asset-return', rawId);
                if (detail.type !== 'asset-return') {
                    loadError = 'Dokumen ini bukan Pengembalian Aset.';
                } else if (!detail.can_edit) {
                    loadError = 'Dokumen ini sudah dikonfirmasi dan tidak dapat diubah.';
                } else {
                    recordId = detail.id;
                    returnDate = detail.date || todayIso();
                    notes = detail.notes || '';
                    sender = employeeOption(detail.sender);
                    receiver = employeeOption(detail.receiver);
                }
            }
        } catch (err) {
            loadError = err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            loading = false;
        }
    });

    async function save() {
        error = '';
        if (!sender) {
            error = 'Pilih karyawan yang mengembalikan item.';
            return;
        }
        if (!receiver) {
            error = 'Pilih penerima IT.';
            return;
        }
        if (!returnDate) {
            error = 'Tanggal pengembalian wajib diisi.';
            return;
        }
        submitting = true;
        const payload = {
            sender_id: sender.id,
            receiver_id: receiver.id,
            return_date: returnDate,
            notes: notes.trim(),
        };
        try {
            const detail = recordId
                ? await updateRequest('asset-return', recordId, payload)
                : await createRequest('asset-return', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/asset-return`);
                return;
            }
            error = err instanceof Error ? err.message : 'Pengembalian gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Pengembalian Aset — IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Menyiapkan formulir…" /></section>
{:else if notOfficer}
    <section class="frame empty-page">
        <p class="eyebrow">Khusus IT Officer</p>
        <h1>Akses terbatas</h1>
        <p class="empty-lede">
            Formulir Pengembalian Aset hanya dapat digunakan oleh IT Officer.
        </p>
        <a class="btn btn-secondary" href="{base}/">Kembali ke beranda</a>
    </section>
{:else if loadError}
    <section class="frame empty-page">
        <p class="eyebrow">Pengembalian aset</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests?scope=all">Lihat antrean</a>
    </section>
{:else}
    <FormShell
        eyebrow="Dokumen IT Officer"
        title={recordId ? 'Ubah Pengembalian Aset' : 'Pengembalian Aset'}
        lede="Buat dokumen pengembalian, lalu muat aset aktif karyawan dari halaman detail."
        submitLabel={recordId ? 'Simpan perubahan' : 'Simpan & buka detail'}
        note="Setelah draft dibuat, gunakan tombol Muat item untuk mengambil aset, aksesori, dan consumable terkait."
        {submitting}
        {error}
        onSubmit={save}
    >
        <div class="form-block">
            <div class="form-block-head">
                <h2>Pihak pengembalian</h2>
                <p>Pilih karyawan yang mengembalikan dan penerima dari IT.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Dikembalikan oleh" forId="return-sender" required>
                    <SearchSelect
                        id="return-sender"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama karyawan…"
                        selected={sender}
                        onSelect={(option) => (sender = option)}
                        required
                    />
                </FieldRow>
                <FieldRow label="Diterima oleh (IT)" forId="return-receiver" required>
                    <SearchSelect
                        id="return-receiver"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama IT Officer…"
                        selected={receiver}
                        onSelect={(option) => (receiver = option)}
                        required
                    />
                </FieldRow>
            </div>
            <div class="field-grid">
                <FieldRow label="Tanggal pengembalian" forId="return-date" required>
                    <input
                        id="return-date"
                        class="input"
                        type="date"
                        bind:value={returnDate}
                        required
                    />
                </FieldRow>
                <FieldRow label="Catatan" forId="return-notes">
                    <input
                        id="return-notes"
                        class="input"
                        type="text"
                        maxlength="5000"
                        bind:value={notes}
                    />
                </FieldRow>
            </div>
        </div>

        <svelte:fragment slot="aside">
            <div class="aside-card">
                <p class="eyebrow">Alur dokumen</p>
                <ol class="flow-list">
                    <li><span>1</span><div><strong>Buat draft</strong><small>Tentukan karyawan dan penerima IT.</small></div></li>
                    <li><span>2</span><div><strong>Muat item</strong><small>Ambil aset aktif, aksesori, dan consumable.</small></div></li>
                    <li><span>3</span><div><strong>Tanda tangan</strong><small>Konfirmasi pengembalian dan proses stok.</small></div></li>
                </ol>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Catatan</p>
                <p class="aside-hint">Item dimuat dari assignment aktif karyawan. Kondisi item dapat diubah sebelum konfirmasi.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
