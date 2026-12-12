<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        downloadRequestPdf,
        getRequest,
        submitRequest,
        type RequestDetail,
        type RequestType,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import {
        formatDate,
        formatDateTime,
        formatNumber,
        stateLabel,
        stateTone,
    } from '$lib/format';

    const submittable: RequestType[] = [
        'asset-request',
        'account-request',
        'material-request',
    ];

    let loading = true;
    let error = '';
    let actionError = '';
    let record: RequestDetail | null = null;
    let submitting = false;
    let pdfBusy = false;

    $: type = $page.params.type || '';
    $: recordId = Number($page.params.id);
    $: canSubmit = Boolean(
        record && record.can_edit && submittable.includes(record.type),
    );
    $: editHref = record ? `${base}/forms/${record.type}?id=${record.id}` : `${base}/`;
    $: displayState = record
        ? stateLabel(record.state, record.state_label, {
              type: record.type,
              isOfficer: $session.is_officer,
          })
        : '';

    onMount(async () => {
        const state = await requireSession(`${base}/requests/${type}/${recordId}`);
        if (!state.authenticated) return;
        if (!Number.isInteger(recordId) || recordId <= 0) {
            error = 'Nomor dokumen tidak valid.';
            loading = false;
            return;
        }
        try {
            record = await getRequest(type as RequestType, recordId);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${type}/${recordId}`);
                return;
            }
            error = err instanceof Error ? err.message : 'Dokumen tidak dapat dimuat.';
        } finally {
            loading = false;
        }
    });

    async function submitDraft() {
        if (!record) return;
        actionError = '';
        submitting = true;
        try {
            record = await submitRequest(record.type, record.id);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Dokumen gagal dikirim.';
        } finally {
            submitting = false;
        }
    }

    async function downloadPdf() {
        if (!record || pdfBusy) return;
        actionError = '';
        pdfBusy = true;
        try {
            await downloadRequestPdf(record.type, record.id, record.name);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'PDF gagal diunduh.';
        } finally {
            pdfBusy = false;
        }
    }
</script>

<svelte:head>
    <title>{record?.name || 'Detail dokumen'} — IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Memuat dokumen…" /></section>
{:else if error}
    <section class="frame empty-page">
        <p class="eyebrow">Detail dokumen</p>
        <h1>Dokumen tidak dapat dibuka</h1>
        <p class="empty-lede">{error}</p>
        <a class="btn btn-secondary" href="{base}/requests">Kembali ke aktivitas</a>
    </section>
{:else if record}
    <section class="detail-head">
        <div class="frame detail-head-inner">
            <nav class="crumbs" aria-label="Breadcrumb">
                <a href="{base}/">Beranda</a>
                <span aria-hidden="true">/</span>
                <a href="{base}/requests">Aktivitas</a>
                <span aria-hidden="true">/</span>
                <span>{record.name}</span>
            </nav>

            <div class="detail-title-row">
                <div>
                    <p class="eyebrow">{record.type_label}</p>
                    <h1>{record.name}</h1>
                    <p class="detail-subtitle">
                        {record.employee?.name || '-'} • {record.department || 'Tanpa departemen'}
                        • {formatDate(record.date)}
                    </p>
                </div>
                <div class="detail-actions">
                    <StatusBadge code={stateTone(record.state)} label={displayState} />
                    {#if record.can_edit}
                        <a class="btn btn-secondary btn-sm" href={editHref}>Ubah draft</a>
                    {/if}
                    {#if canSubmit}
                        <button
                            type="button"
                            class="btn btn-primary btn-sm"
                            disabled={submitting}
                            on:click={submitDraft}
                        >
                            {submitting ? 'Mengirim…' : 'Kirim sekarang'}
                        </button>
                    {/if}
                    {#if record.can_download_pdf}
                        <button
                            type="button"
                            class="btn btn-secondary btn-sm"
                            disabled={pdfBusy}
                            on:click={downloadPdf}
                        >
                            {pdfBusy ? 'Menyiapkan PDF…' : 'Unduh PDF'}
                        </button>
                    {/if}
                </div>
            </div>
        </div>
    </section>

    <section class="frame detail-layout">
        <div class="detail-main">
            {#if actionError}
                <div class="alert alert-error" role="alert">{actionError}</div>
            {/if}

            <div class="detail-card">
                <div class="detail-card-head">
                    <h2>Informasi dokumen</h2>
                </div>
                <div class="info-grid">
                    <div class="info-item">
                        <span>Nomor dokumen</span>
                        <strong>{record.name}</strong>
                    </div>
                    <div class="info-item">
                        <span>Jenis</span>
                        <strong>{record.type_label}</strong>
                    </div>
                    <div class="info-item">
                        <span>Tanggal</span>
                        <strong>{formatDate(record.date)}</strong>
                    </div>
                    <div class="info-item">
                        <span>Dibuat</span>
                        <strong>{formatDateTime(record.created_at)}</strong>
                    </div>
                    <div class="info-item">
                        <span>Status</span>
                        <strong>{displayState}</strong>
                    </div>
                    <div class="info-item">
                        <span>Diperbarui</span>
                        <strong>{formatDateTime(record.updated_at)}</strong>
                    </div>
                </div>
            </div>

            {#if record.type === 'asset-request'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail permintaan aset</h2></div>
                    <div class="info-grid">
                        <div class="info-item">
                            <span>Kategori aset</span>
                            <strong>{record.category?.name || '-'}</strong>
                        </div>
                    </div>
                    <div class="text-block">
                        <span>Alasan / kebutuhan</span>
                        <p>{record.reason || 'Tidak ada keterangan.'}</p>
                    </div>
                </div>
            {:else if record.type === 'account-request'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail permintaan akun</h2></div>
                    <div class="info-grid">
                        <div class="info-item">
                            <span>Jenis akun</span>
                            <strong>{record.account_type_label || record.account_type || '-'}</strong>
                        </div>
                    </div>
                    <div class="text-block">
                        <span>Alasan / kebutuhan akses</span>
                        <p>{record.reason || 'Tidak ada keterangan.'}</p>
                    </div>
                </div>
            {:else if record.type === 'material-request'}
                <div class="detail-card">
                    <div class="detail-card-head">
                        <h2>Daftar material</h2>
                        <span class="detail-count">{record.lines?.length || 0} item</span>
                    </div>
                    <div class="info-grid info-grid-tight">
                        <div class="info-item">
                            <span>Prioritas</span>
                            <strong>{record.priority_label || record.priority || '-'}</strong>
                        </div>
                    </div>
                    <div class="line-table-wrap">
                        <table class="line-table">
                            <thead>
                                <tr>
                                    <th>Item</th>
                                    <th>Diminta</th>
                                    <th>Terpenuhi</th>
                                    <th>Sisa</th>
                                    <th>Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {#each record.lines || [] as line}
                                    <tr>
                                        <td>
                                            <strong>{line.name}</strong>
                                            {#if line.description}<small>{line.description}</small>{/if}
                                            {#if line.purpose}<small>{line.purpose}</small>{/if}
                                        </td>
                                        <td>{formatNumber(line.quantity)} {line.uom}</td>
                                        <td>{formatNumber(line.qty_fulfilled || 0)}</td>
                                        <td>{formatNumber(line.qty_remaining ?? line.quantity)}</td>
                                        <td>{line.fulfillment_status_label || '-'}</td>
                                    </tr>
                                {/each}
                            </tbody>
                        </table>
                    </div>
                    {#if record.reason || record.notes}
                        <div class="text-block">
                            {#if record.reason}<span>Alasan</span><p>{record.reason}</p>{/if}
                            {#if record.notes}<span>Catatan</span><p>{record.notes}</p>{/if}
                        </div>
                    {/if}
                </div>
            {:else if record.type === 'damage-report'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail kerusakan</h2></div>
                    <div class="info-grid">
                        <div class="info-item">
                            <span>Jenis kerusakan</span>
                            <strong>{record.damage_type_label || record.damage_type || '-'}</strong>
                        </div>
                        <div class="info-item">
                            <span>Aset</span>
                            <strong>{record.asset?.label || '-'}</strong>
                        </div>
                        <div class="info-item">
                            <span>Asset tag</span>
                            <strong>{record.asset?.asset_tag || '-'}</strong>
                        </div>
                        <div class="info-item">
                            <span>Serial</span>
                            <strong>{record.asset?.serial || '-'}</strong>
                        </div>
                        <div class="info-item">
                            <span>Kondisi tercatat</span>
                            <strong>{record.asset?.condition_label || '-'}</strong>
                        </div>
                    </div>
                    <div class="text-block">
                        <span>Deskripsi kerusakan</span>
                        <p>{record.description || 'Tidak ada keterangan.'}</p>
                    </div>
                    {#if record.action_taken}
                        <div class="text-block">
                            <span>Tindakan yang sudah dicoba</span>
                            <p>{record.action_taken}</p>
                        </div>
                    {/if}
                </div>
            {/if}
        </div>

        <aside class="detail-aside">
            <div class="aside-card">
                <p class="eyebrow">Pemohon</p>
                <p class="aside-value">{record.employee?.name || '-'}</p>
                <p class="aside-hint">{record.department || 'Tanpa departemen'}</p>
                {#if record.employee?.job_title}
                    <p class="aside-hint">{record.employee.job_title}</p>
                {/if}
            </div>

            <div class="aside-card aside-card-soft">
                <p class="eyebrow">Bantuan</p>
                <p class="aside-hint">
                    Butuh perubahan setelah dokumen dikirim? Hubungi tim IT atau buat tiket bantuan.
                </p>
                <a class="text-link" href="/ui/ticket/new">Buat tiket IT →</a>
            </div>
        </aside>
    </section>
{/if}
