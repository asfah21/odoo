<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getConfig,
        getRequest,
        updateRequest,
        type HomeConfig,
        type RequestDetail,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, todayIso } from '$lib/format';

    let loading = true;
    let employeeMissing = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let config: HomeConfig | null = null;
    let recordId: number | null = null;
    let requestDate = todayIso();
    let accountType = '';
    let reason = '';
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
            config = await getConfig();
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('account-request', rawId);
                if (detail.type !== 'account-request') {
                    loadError = 'Dokumen ini bukan permintaan akun.';
                } else {
                    original = detail;
                    recordId = detail.id;
                    requestDate = detail.date || todayIso();
                    accountType = detail.account_type || '';
                    reason = detail.reason || '';
                    if (!detail.can_edit) {
                        loadError = 'Dokumen ini sudah dikirim dan tidak dapat diubah.';
                    }
                }
            }
        } catch (err) {
            loadError =
                err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            loading = false;
        }
    });

    async function save(submit: boolean) {
        error = '';
        if (!accountType) {
            error = 'Pilih jenis akun terlebih dahulu.';
            return;
        }
        if (!requestDate) {
            error = 'Tanggal permintaan wajib diisi.';
            return;
        }
        submitting = true;
        const payload = {
            account_type: accountType,
            request_date: requestDate,
            reason: reason.trim(),
            submit,
        };
        try {
            const detail = recordId
                ? await updateRequest('account-request', recordId, payload)
                : await createRequest('account-request', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/account-request`);
                return;
            }
            error = err instanceof Error ? err.message : 'Permintaan gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Permintaan Akun — IT Self Service</title>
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
        <p class="eyebrow">Permintaan akun</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests">Lihat aktivitas</a>
    </section>
{:else}
    <FormShell
        eyebrow="Formulir karyawan"
        title={recordId ? 'Ubah Permintaan Akun' : 'Permintaan Akun'}
        lede="Ajukan akun kerja baru atau akses aplikasi yang dibutuhkan untuk pekerjaan Anda."
        submitLabel={recordId ? 'Simpan dan kirim' : 'Kirim permintaan'}
        draftLabel="Simpan draft"
        note="Pastikan jenis akun dan alasannya sudah benar. Tim IT akan memverifikasi permintaan."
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
                <h2>Detail akun</h2>
                <p>Pilih layanan dan jelaskan kebutuhan aksesnya.</p>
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
                <FieldRow label="Jenis akun" forId="account-type" required>
                    <select id="account-type" class="input select" bind:value={accountType} required>
                        <option value="">Pilih jenis akun…</option>
                        {#each config?.choices.account_types || [] as option}
                            <option value={option.value}>{option.label}</option>
                        {/each}
                    </select>
                </FieldRow>
            </div>
            <FieldRow
                label="Alasan / kebutuhan akses"
                forId="reason"
                hint="Sebutkan pekerjaan atau tim yang membutuhkan akses ini."
            >
                <textarea
                    id="reason"
                    class="input textarea"
                    rows="5"
                    maxlength="5000"
                    placeholder="Contoh: Membutuhkan akses Google Workspace untuk kolaborasi tim…"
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
                <p class="eyebrow">Jenis akun</p>
                <p class="aside-label">Layanan yang tersedia</p>
                <ul class="plain-list">
                    {#each config?.choices.account_types || [] as option}
                        <li>{option.label}</li>
                    {/each}
                </ul>
                <p class="aside-hint">
                    Akun dibuat setelah permintaan diverifikasi dan disetujui.
                </p>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Tanggal dibuat</p>
                <p class="aside-value">{formatDate(requestDate)}</p>
                <p class="aside-hint">Nomor dokumen dibuat otomatis saat disimpan.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
