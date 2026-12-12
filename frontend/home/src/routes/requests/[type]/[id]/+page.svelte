<script lang="ts">
    import { onMount, tick } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import Icon from '$lib/components/Icon.svelte';
    import StatusBadge from '$lib/components/StatusBadge.svelte';
    import SignaturePad from '$lib/components/SignaturePad.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        downloadRequestExcel,
        downloadRequestPdf,
        fulfillMaterialRequest,
        getRequest,
        loadReturnItems,
        requestAction,
        signRequest,
        submitRequest,
        updateReturnLines,
        type AssetReturnLine,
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
    const officerTypes: RequestType[] = ['handover', 'item-handover', 'asset-return'];

    let loading = true;
    let error = '';
    let actionError = '';
    let record: RequestDetail | null = null;
    let submitting = false;
    let pdfBusy = false;
    let excelBusy = false;
    let actionBusy = false;
    let signatureData = '';
    let signatureBusy = false;
    let returnDrafts: Record<number, { condition: string; notes: string }> = {};
    let returnLinesBusy = false;
    let loadItemsBusy = false;
    let fulfillOpen = false;
    let fulfillBusy = false;
    let fulfillError = '';
    let fulfillDialog: HTMLDivElement | null = null;
    let fulfillTrigger: HTMLButtonElement | null = null;
    let fulfillLines: {
        id: number;
        name: string;
        uom: string;
        remaining: number;
        qty: number;
    }[] = [];

    $: type = $page.params.type || '';
    $: recordId = Number($page.params.id);
    $: canSubmit = Boolean(
        record && record.can_edit && submittable.includes(record.type),
    );
    $: isOfficerDoc = Boolean(record && officerTypes.includes(record.type));
    $: canSign = Boolean(record && record.can_edit && isOfficerDoc && $session.is_officer);
    $: canEditDraft = Boolean(
        record && record.can_edit && (!isOfficerDoc || $session.is_officer),
    );
    $: canEditReturn = Boolean(
        record && record.type === 'asset-return' && record.can_edit && $session.is_officer,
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
            syncReturnDrafts();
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

    function syncReturnDrafts() {
        const next: Record<number, { condition: string; notes: string }> = {};
        for (const line of record?.return_lines || []) {
            next[line.id] = {
                condition: line.condition || 'good',
                notes: line.notes || '',
            };
        }
        returnDrafts = next;
    }

    function draftCondition(line: AssetReturnLine): string {
        return returnDrafts[line.id]?.condition || line.condition || 'good';
    }

    function draftNotes(line: AssetReturnLine): string {
        return returnDrafts[line.id]?.notes ?? line.notes ?? '';
    }

    function updateReturnDraft(
        line: AssetReturnLine,
        field: 'condition' | 'notes',
        value: string,
    ) {
        returnDrafts = {
            ...returnDrafts,
            [line.id]: {
                condition: field === 'condition' ? value : draftCondition(line),
                notes: field === 'notes' ? value : draftNotes(line),
            },
        };
    }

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

    async function downloadExcel() {
        if (!record || excelBusy) return;
        actionError = '';
        excelBusy = true;
        try {
            await downloadRequestExcel(record.type, record.id, record.name);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Excel gagal diunduh.';
        } finally {
            excelBusy = false;
        }
    }

    async function performAction(action: string) {
        if (!record || actionBusy) return;
        if (action === 'reject' && !window.confirm('Tolak dokumen ini?')) return;
        actionError = '';
        actionBusy = true;
        try {
            record = await requestAction(record.type, record.id, action);
            syncReturnDrafts();
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Aksi gagal dijalankan.';
        } finally {
            actionBusy = false;
        }
    }

    async function signDocument() {
        if (!record || signatureBusy) return;
        if (!signatureData) {
            actionError = 'Tanda tangan wajib diisi sebelum konfirmasi.';
            return;
        }
        actionError = '';
        signatureBusy = true;
        try {
            let current = record;
            if (current.type === 'asset-return' && canEditReturn) {
                // Persist condition/notes edits before locking the document.
                current = await updateReturnLines(
                    current.id,
                    Object.entries(returnDrafts).map(([id, value]) => ({
                        id: Number(id),
                        condition: value.condition,
                        notes: value.notes,
                    })),
                );
            }
            record = await signRequest(current.type, current.id, signatureData);
            signatureData = '';
            syncReturnDrafts();
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Dokumen gagal ditandatangani.';
        } finally {
            signatureBusy = false;
        }
    }

    async function loadItems() {
        if (!record || loadItemsBusy) return;
        actionError = '';
        loadItemsBusy = true;
        try {
            record = await loadReturnItems(record.id);
            syncReturnDrafts();
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Item gagal dimuat.';
        } finally {
            loadItemsBusy = false;
        }
    }

    async function saveReturnLines() {
        if (!record || returnLinesBusy) return;
        actionError = '';
        returnLinesBusy = true;
        try {
            const lines = Object.entries(returnDrafts).map(([id, value]) => ({
                id: Number(id),
                condition: value.condition,
                notes: value.notes,
            }));
            record = await updateReturnLines(record.id, lines);
            syncReturnDrafts();
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            actionError = err instanceof Error ? err.message : 'Item gagal disimpan.';
        } finally {
            returnLinesBusy = false;
        }
    }

    function openFulfill() {
        if (!record) return;
        fulfillError = '';
        fulfillLines = (record.lines || [])
            .filter((line) => line.id && (line.qty_remaining || 0) > 0)
            .map((line) => ({
                id: line.id as number,
                name: line.name,
                uom: line.uom,
                remaining: line.qty_remaining || 0,
                qty: line.qty_remaining || 0,
            }));
        fulfillOpen = fulfillLines.length > 0;
        if (fulfillOpen) {
            void tick().then(() => {
                fulfillDialog
                    ?.querySelector<HTMLElement>('input:not([disabled]), button:not([disabled])')
                    ?.focus();
            });
        }
    }

    async function closeFulfill() {
        fulfillOpen = false;
        await tick();
        fulfillTrigger?.focus();
    }

    function handleFulfillKeydown(event: KeyboardEvent) {
        if (!fulfillOpen) return;
        if (event.key === 'Escape') {
            event.preventDefault();
            void closeFulfill();
            return;
        }
        if (event.key !== 'Tab' || !fulfillDialog) return;
        const focusable = Array.from(
            fulfillDialog.querySelectorAll<HTMLElement>(
                'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href]',
            ),
        ).filter((element) => element.offsetParent !== null);
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }

    async function submitFulfill() {
        if (!record || fulfillBusy) return;
        fulfillError = '';
        fulfillBusy = true;
        try {
            record = await fulfillMaterialRequest(
                record.id,
                fulfillLines.map((line) => ({
                    id: line.id,
                    qty_to_fulfill: Number(line.qty) || 0,
                })),
            );
            await closeFulfill();
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/requests/${record.type}/${record.id}`);
                return;
            }
            fulfillError = err instanceof Error ? err.message : 'Fulfillment gagal.';
        } finally {
            fulfillBusy = false;
        }
    }
</script>

<svelte:head>
    <title>{record?.name || 'Detail dokumen'} — IT Self Service</title>
</svelte:head>

<svelte:window on:keydown={handleFulfillKeydown} />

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
                    {#if canEditDraft}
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
                        <button
                            type="button"
                            class="btn btn-secondary btn-sm"
                            disabled={excelBusy}
                            on:click={downloadExcel}
                        >
                            {excelBusy ? 'Menyiapkan Excel…' : 'Unduh Excel'}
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
                    <div class="info-item"><span>Nomor dokumen</span><strong>{record.name}</strong></div>
                    <div class="info-item"><span>Jenis</span><strong>{record.type_label}</strong></div>
                    <div class="info-item"><span>Tanggal</span><strong>{formatDate(record.date)}</strong></div>
                    <div class="info-item"><span>Dibuat</span><strong>{formatDateTime(record.created_at)}</strong></div>
                    <div class="info-item"><span>Status</span><strong>{displayState}</strong></div>
                    <div class="info-item"><span>Diperbarui</span><strong>{formatDateTime(record.updated_at)}</strong></div>
                </div>
            </div>

            {#if record.type === 'asset-request'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail permintaan aset</h2></div>
                    <div class="info-grid">
                        <div class="info-item"><span>Kategori aset</span><strong>{record.category?.name || '-'}</strong></div>
                    </div>
                    <div class="text-block"><span>Alasan / kebutuhan</span><p>{record.reason || 'Tidak ada keterangan.'}</p></div>
                </div>
            {:else if record.type === 'account-request'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail permintaan akun</h2></div>
                    <div class="info-grid">
                        <div class="info-item"><span>Jenis akun</span><strong>{record.account_type_label || record.account_type || '-'}</strong></div>
                    </div>
                    <div class="text-block"><span>Alasan / kebutuhan akses</span><p>{record.reason || 'Tidak ada keterangan.'}</p></div>
                </div>
            {:else if record.type === 'material-request'}
                <div class="detail-card">
                    <div class="detail-card-head">
                        <h2>Daftar material</h2>
                        <span class="detail-count">{record.lines?.length || 0} item</span>
                    </div>
                    <div class="info-grid info-grid-tight">
                        <div class="info-item"><span>Prioritas</span><strong>{record.priority_label || record.priority || '-'}</strong></div>
                    </div>
                    <div class="line-table-wrap">
                        <table class="line-table">
                            <thead><tr><th>Item</th><th>Diminta</th><th>Terpenuhi</th><th>Sisa</th><th>Status</th></tr></thead>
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
                        <div class="info-item"><span>Jenis kerusakan</span><strong>{record.damage_type_label || record.damage_type || '-'}</strong></div>
                        <div class="info-item"><span>Aset</span><strong>{record.asset?.label || '-'}</strong></div>
                        <div class="info-item"><span>Asset tag</span><strong>{record.asset?.asset_tag || '-'}</strong></div>
                        <div class="info-item"><span>Serial</span><strong>{record.asset?.serial || '-'}</strong></div>
                        <div class="info-item"><span>Kondisi tercatat</span><strong>{record.asset?.condition_label || '-'}</strong></div>
                    </div>
                    <div class="text-block"><span>Deskripsi kerusakan</span><p>{record.description || 'Tidak ada keterangan.'}</p></div>
                    {#if record.action_taken}
                        <div class="text-block"><span>Tindakan yang sudah dicoba</span><p>{record.action_taken}</p></div>
                    {/if}
                </div>
            {:else if record.type === 'handover'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail handover</h2></div>
                    <div class="info-grid">
                        <div class="info-item"><span>Aset</span><strong>{record.asset?.label || '-'}</strong></div>
                        <div class="info-item"><span>Asset tag</span><strong>{record.asset?.asset_tag || '-'}</strong></div>
                        <div class="info-item"><span>Serial</span><strong>{record.asset?.serial || '-'}</strong></div>
                        <div class="info-item"><span>Pengirim</span><strong>{record.sender?.name || '-'}</strong></div>
                        <div class="info-item"><span>Penerima</span><strong>{record.receiver?.name || '-'}</strong></div>
                        <div class="info-item"><span>Tanda tangan</span><strong>{record.has_signature ? 'Sudah ada' : 'Belum ada'}</strong></div>
                    </div>
                    <div class="text-block"><span>Catatan</span><p>{record.notes || 'Tidak ada catatan.'}</p></div>
                </div>
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Aksesori</h2><span class="detail-count">{record.accessories?.length || 0} item</span></div>
                    <div class="line-table-wrap">
                        <table class="line-table">
                            <thead><tr><th>Nama</th><th>Jumlah</th><th>Kondisi</th><th>Serial</th></tr></thead>
                            <tbody>
                                {#each record.accessories || [] as line}
                                    <tr><td>{line.name}</td><td>{formatNumber(line.quantity)}</td><td>{line.condition_label}</td><td>{line.serial_number || '-'}</td></tr>
                                {/each}
                            </tbody>
                        </table>
                    </div>
                </div>
            {:else if record.type === 'item-handover'}
                <div class="detail-card">
                    <div class="detail-card-head"><h2>Detail serah terima</h2></div>
                    <div class="info-grid">
                        <div class="info-item"><span>Pengirim</span><strong>{record.sender?.name || '-'}</strong></div>
                        <div class="info-item"><span>Penerima</span><strong>{record.receiver?.name || '-'}</strong></div>
                        <div class="info-item"><span>Tanda tangan</span><strong>{record.has_signature ? 'Sudah ada' : 'Belum ada'}</strong></div>
                        <div class="info-item"><span>Total item</span><strong>{record.total_items || 0}</strong></div>
                    </div>
                    <div class="text-block"><span>Catatan</span><p>{record.notes || 'Tidak ada catatan.'}</p></div>
                    <div class="line-table-wrap">
                        <table class="line-table">
                            <thead><tr><th>Item</th><th>Jenis</th><th>Jumlah</th><th>Catatan</th></tr></thead>
                            <tbody>
                                {#each record.item_lines || [] as line}
                                    <tr>
                                        <td><strong>{line.asset?.label || line.consumable?.label || '-'}</strong>{#if line.consumable}<small>{formatNumber(line.qty_available)} {line.uom} tersedia</small>{/if}</td>
                                        <td>{line.item_type_label}</td>
                                        <td>{formatNumber(line.quantity)} {line.uom || ''}</td>
                                        <td>{line.notes || '-'}</td>
                                    </tr>
                                {/each}
                            </tbody>
                        </table>
                    </div>
                </div>
            {:else if record.type === 'asset-return'}
                <div class="detail-card">
                    <div class="detail-card-head">
                        <h2>Detail pengembalian</h2>
                        {#if canEditReturn}
                            <button
                                type="button"
                                class="btn btn-secondary btn-sm"
                                disabled={loadItemsBusy}
                                on:click={loadItems}
                            >
                                {loadItemsBusy ? 'Memuat…' : 'Muat item'}
                            </button>
                        {/if}
                    </div>
                    <div class="info-grid">
                        <div class="info-item"><span>Dikembalikan oleh</span><strong>{record.sender?.name || '-'}</strong></div>
                        <div class="info-item"><span>Diterima oleh (IT)</span><strong>{record.receiver?.name || '-'}</strong></div>
                        <div class="info-item"><span>Tanda tangan</span><strong>{record.has_signature ? 'Sudah ada' : 'Belum ada'}</strong></div>
                        <div class="info-item"><span>Total item</span><strong>{record.total_items || 0}</strong></div>
                    </div>
                    <div class="text-block"><span>Catatan</span><p>{record.notes || 'Tidak ada catatan.'}</p></div>
                    <div class="line-table-wrap">
                        <table class="line-table">
                            <thead><tr><th>Item</th><th>Jumlah</th><th>Kondisi</th><th>Serial</th><th>Catatan</th></tr></thead>
                            <tbody>
                                {#each record.return_lines || [] as line}
                                    <tr>
                                        <td>
                                            <strong>{line.asset?.label || line.consumable?.label || line.name || '-'}</strong>
                                            {#if line.source_reference}<small>Sumber: {line.source_reference}</small>{/if}
                                        </td>
                                        <td>{formatNumber(line.quantity)}</td>
                                        <td>
                                            {#if canEditReturn}
                                                <select
                                                    class="input select input-compact"
                                                    value={draftCondition(line)}
                                                    on:change={(event) =>
                                                        updateReturnDraft(
                                                            line,
                                                            'condition',
                                                            (event.currentTarget as HTMLSelectElement).value,
                                                        )}
                                                >
                                                    <option value="good">Good</option>
                                                    <option value="degraded">Degraded</option>
                                                    <option value="broken">Broken</option>
                                                </select>
                                            {:else}
                                                {line.condition_label || '-'}
                                            {/if}
                                        </td>
                                        <td>{line.serial_number || '-'}</td>
                                        <td>
                                            {#if canEditReturn}
                                                <input
                                                    class="input input-compact"
                                                    type="text"
                                                    value={draftNotes(line)}
                                                    on:input={(event) =>
                                                        updateReturnDraft(
                                                            line,
                                                            'notes',
                                                            (event.currentTarget as HTMLInputElement).value,
                                                        )}
                                                />
                                            {:else}
                                                {line.notes || '-'}
                                            {/if}
                                        </td>
                                    </tr>
                                {/each}
                            </tbody>
                        </table>
                    </div>
                    {#if canEditReturn && record.return_lines?.length}
                        <div class="inline-actions">
                            <button
                                type="button"
                                class="btn btn-secondary btn-sm"
                                disabled={returnLinesBusy}
                                on:click={saveReturnLines}
                            >
                                {returnLinesBusy ? 'Menyimpan…' : 'Simpan kondisi & catatan'}
                            </button>
                        </div>
                    {/if}
                </div>
            {/if}

            {#if canSign}
                <div class="detail-card signature-card">
                    <div class="detail-card-head"><h2>Tanda tangan &amp; konfirmasi</h2></div>
                    <SignaturePad
                        label={record.type === 'asset-return' ? 'Tanda tangan pengembali' : 'Tanda tangan penerima'}
                        onChange={(value) => (signatureData = value)}
                        disabled={signatureBusy}
                    />
                    <div class="inline-actions">
                        <button
                            type="button"
                            class="btn btn-primary"
                            disabled={signatureBusy}
                            on:click={signDocument}
                        >
                            {signatureBusy
                                ? 'Memproses…'
                                : record.type === 'asset-return'
                                  ? 'Konfirmasi pengembalian'
                                  : 'Tanda tangan & konfirmasi'}
                        </button>
                    </div>
                </div>
            {/if}
        </div>

        <aside class="detail-aside">
            <div class="aside-card">
                <p class="eyebrow">Pemohon</p>
                <p class="aside-value">{record.employee?.name || record.sender?.name || '-'}</p>
                <p class="aside-hint">{record.department || 'Tanpa departemen'}</p>
                {#if record.employee?.job_title}<p class="aside-hint">{record.employee.job_title}</p>{/if}
            </div>

            {#if $session.is_officer && record.type !== 'handover' && record.type !== 'item-handover' && record.type !== 'asset-return'}
                <div class="aside-card">
                    <p class="eyebrow">Aksi IT Officer</p>
                    <div class="officer-actions">
                        {#if record.type === 'damage-report' && record.state === 'draft'}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} on:click={() => performAction('confirm')}>Konfirmasi kerusakan</button>
                        {:else if record.type === 'damage-report' && record.state === 'confirmed'}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} on:click={() => performAction('resolve')}>Tandai selesai</button>
                        {:else if (record.type === 'asset-request' || record.type === 'account-request') && record.state === 'submitted'}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} on:click={() => performAction('approve')}>Setujui</button>
                        {:else if (record.type === 'asset-request' || record.type === 'account-request') && record.state === 'approved'}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} on:click={() => performAction('fulfill')}>Tandai terpenuhi</button>
                        {:else if record.type === 'material-request' && record.state === 'submitted'}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} on:click={() => performAction('approve')}>Setujui</button>
                        {:else if record.type === 'material-request' && (record.state === 'approved' || record.state === 'partially_fulfilled')}
                            <button type="button" class="btn btn-primary btn-sm" disabled={actionBusy} bind:this={fulfillTrigger} on:click={openFulfill}>Fulfill material</button>
                        {/if}
                        {#if (record.type === 'asset-request' || record.type === 'account-request') && (record.state === 'submitted' || record.state === 'approved')}
                            <button type="button" class="btn btn-secondary btn-sm" disabled={actionBusy} on:click={() => performAction('reject')}>Tolak</button>
                        {/if}
                        {#if record.type === 'material-request' && (record.state === 'submitted' || record.state === 'approved' || record.state === 'partially_fulfilled')}
                            <button type="button" class="btn btn-secondary btn-sm" disabled={actionBusy} on:click={() => performAction('reject')}>Tolak</button>
                        {/if}
                    </div>
                </div>
            {/if}

            <div class="aside-card aside-card-soft">
                <p class="eyebrow">Bantuan</p>
                <p class="aside-hint">Butuh perubahan setelah dokumen dikirim? Hubungi tim IT atau buat tiket bantuan.</p>
                <a class="text-link" href="/ui/ticket/new">
                    Buat tiket IT
                    <Icon name="arrow-up-right" size={14} />
                </a>
            </div>
        </aside>
    </section>

    {#if fulfillOpen}
        <div class="modal-backdrop">
            <div
                class="modal-card"
                role="dialog"
                aria-modal="true"
                aria-labelledby="fulfill-title"
                aria-describedby="fulfill-lede"
                tabindex="-1"
                bind:this={fulfillDialog}
            >
                <div class="modal-head">
                    <div>
                        <p class="eyebrow">Material Request</p>
                        <h2 id="fulfill-title">Fulfill material</h2>
                    </div>
                    <button type="button" class="modal-close" aria-label="Tutup" on:click={closeFulfill}>
                        <Icon name="x" size={18} />
                    </button>
                </div>
                <p class="modal-lede" id="fulfill-lede">Isi jumlah yang benar-benar disiapkan. Sisa yang belum dipenuhi akan tetap terbuka.</p>
                <div class="fulfill-list">
                    {#each fulfillLines as line (line.id)}
                        <div class="fulfill-row">
                            <div>
                                <strong>{line.name}</strong>
                                <small>Sisa {formatNumber(line.remaining)} {line.uom}</small>
                            </div>
                            <input class="input input-compact" type="number" min="0" max={line.remaining} step="0.01" bind:value={line.qty} />
                        </div>
                    {/each}
                </div>
                {#if fulfillError}<div class="alert alert-error" role="alert">{fulfillError}</div>{/if}
                <div class="modal-actions">
                    <button type="button" class="btn btn-secondary" on:click={closeFulfill}>Batal</button>
                    <button type="button" class="btn btn-primary" disabled={fulfillBusy} on:click={submitFulfill}>
                        {fulfillBusy ? 'Menyimpan…' : 'Simpan fulfillment'}
                    </button>
                </div>
            </div>
        </div>
    {/if}
{/if}
