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
        type LookupOption,
        type RequestDetail,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, todayIso } from '$lib/format';

    let loading = true;
    let employeeMissing = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let recordId: number | null = null;
    let requestDate = todayIso();
    let reason = '';
    let category: LookupOption | null = null;
    let original: RequestDetail | null = null;

    onMount(async () => {
        const state = await requireSession();
        if (!state.authenticated) return;
        if (!state.employee) {
            employeeMissing = true;
            loading = false;
            return;
        }
        try {
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('asset-request', rawId);
                if (detail.type !== 'asset-request') {
                    loadError = 'Dokumen ini bukan permintaan aset.';
                } else {
                    original = detail;
                    recordId = detail.id;
                    requestDate = detail.date || todayIso();
                    reason = detail.reason || '';
                    category = detail.category
                        ? { id: detail.category.id, label: detail.category.name }
                        : null;
                    if (!detail.can_edit) {
                        loadError = 'Dokumen ini sudah dikirim dan tidak dapat diubah.';
                    }
                }
            }
        } catch (err) {
            loadError =
                err instanceof Error ? err.message : 'Dokumen tidak dapat dimuat.';
        } finally {
            loading = false;
        }
    });

    async function save(submit: boolean) {
        error = '';
        if (!category) {
            error = 'Pilih kategori aset terlebih dahulu.';
            return;
        }
        if (!requestDate) {
            error = 'Tanggal permintaan wajib diisi.';
            return;
        }
        submitting = true;
        const payload = {
            category_id: category.id,
            request_date: requestDate,
            reason: reason.trim(),
            submit,
        };
        try {
            const detail = recordId
                ? await updateRequest('asset-request', recordId, payload)
                : await createRequest('asset-request', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/asset-request`);
                return;
            }
            error = err instanceof Error ? err.message : 'Permintaan gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Permintaan Aset — IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Menyiapkan formulir…" /></section>
{:else if employeeMissing}
    <section class="frame empty-page">
        <p class="eyebrow">Formulir karyawan</p>
        <h1>Data karyawan belum terhubung</h1>
        <p class="empty-lede">
            Akun Odoo Anda belum memiliki data karyawan. Hubungi tim IT agar akun
            dihubungkan sebelum mengirim permintaan.
        </p>
        <a class="btn btn-secondary" href="{base}/">Kembali ke beranda</a>
    </section>
{:else if loadError}
    <section class="frame empty-page">
        <p class="eyebrow">Permintaan aset</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests">Lihat aktivitas</a>
    </section>
{:else}
    <FormShell
        eyebrow="Formulir karyawan"
        title={recordId ? 'Ubah Permintaan Aset' : 'Permintaan Aset'}
        lede="Ajukan perangkat IT yang Anda butuhkan. Permintaan akan diperiksa oleh atasan dan tim IT."
        submitLabel={recordId ? 'Simpan dan kirim' : 'Kirim permintaan'}
        draftLabel="Simpan draft"
        note="Draft bisa dilanjutkan nanti. Setelah dikirim, permintaan tidak dapat diubah dari portal."
        {submitting}
        {error}
        onSubmit={() => save(true)}
        onDraft={() => save(false)}
    >
        <div class="form-block">
            <div class="form-block-head">
                <h2>Pemohon</h2>
                <p>Diambil otomatis dari akun Odoo yang sedang aktif.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Nama pemohon" forId="requester">
                    <input
                        id="requester"
                        class="input"
                        type="text"
                        readonly
                        value={original?.employee?.name || $session.employee?.name || ''}
                    />
                </FieldRow>
                <FieldRow label="Departemen" forId="department">
                    <input
                        id="department"
                        class="input"
                        type="text"
                        readonly
                        value={original?.employee?.department || $session.employee?.department || '-'}
                    />
                </FieldRow>
            </div>
        </div>

        <div class="form-block">
            <div class="form-block-head">
                <h2>Detail permintaan</h2>
                <p>Pilih kategori dan jelaskan kebutuhan Anda.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Tanggal permintaan" forId="request-date" required>
                    <input
                        id="request-date"
                        class="input"
                        type="date"
                        bind:value={requestDate}
                        required
                    />
                </FieldRow>
                <FieldRow label="Kategori aset" forId="asset-category" required>
                    <SearchSelect
                        id="asset-category"
                        endpoint="/lookups/categories"
                        placeholder="Cari kategori, misalnya Laptop…"
                        selected={category}
                        onSelect={(option) => (category = option)}
                        required
                    />
                </FieldRow>
            </div>
            <FieldRow
                label="Alasan / kebutuhan"
                forId="reason"
                hint="Jelaskan singkat untuk pekerjaan apa perangkat ini dibutuhkan."
            >
                <textarea
                    id="reason"
                    class="input textarea"
                    rows="5"
                    maxlength="5000"
                    placeholder="Contoh: Laptop lama sudah tidak dapat menjalankan aplikasi desain…"
                    bind:value={reason}
                ></textarea>
            </FieldRow>
        </div>

        {#if original && !original.can_edit}
            <div class="alert alert-warn" role="status">
                Dokumen ini sudah dikirim sehingga tidak dapat diubah dari portal.
            </div>
        {/if}

        <svelte:fragment slot="aside">
            <div class="aside-card">
                <p class="eyebrow">Alur permintaan</p>
                <ol class="flow-list">
                    <li>
                        <span>1</span>
                        <div><strong>Kirim</strong><small>Permintaan masuk ke antrean IT.</small></div>
                    </li>
                    <li>
                        <span>2</span>
                        <div><strong>Ditinjau</strong><small>Atasan dan IT memeriksa kebutuhan.</small></div>
                    </li>
                    <li>
                        <span>3</span>
                        <div><strong>Disiapkan</strong><small>Aset diserahkan sesuai ketersediaan.</small></div>
                    </li>
                </ol>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Tanggal dibuat</p>
                <p class="aside-value">{formatDate(requestDate)}</p>
                <p class="aside-hint">Nomor dokumen dibuat otomatis saat disimpan.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
