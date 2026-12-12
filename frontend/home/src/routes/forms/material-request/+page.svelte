<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import Icon from '$lib/components/Icon.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getConfig,
        getRequest,
        updateRequest,
        type HomeConfig,
        type MaterialLine,
        type RequestDetail,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { formatDate, formatNumber, todayIso } from '$lib/format';

    interface EditableLine {
        key: string;
        id?: number;
        name: string;
        description: string;
        quantity: number;
        uom: string;
        purpose: string;
        reason: string;
        notes: string;
    }

    let loading = true;
    let employeeMissing = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let config: HomeConfig | null = null;
    let recordId: number | null = null;
    let requestDate = todayIso();
    let priority = 'p2';
    let reason = '';
    let notes = '';
    let lines: EditableLine[] = [];
    let original: RequestDetail | null = null;

    function newLine(): EditableLine {
        return {
            key: `new-${Date.now()}-${Math.random().toString(36).slice(2)}`,
            name: '',
            description: '',
            quantity: 1,
            uom: 'Unit',
            purpose: '',
            reason: '',
            notes: '',
        };
    }

    function fromLine(line: MaterialLine): EditableLine {
        return {
            key: `line-${line.id ?? Math.random().toString(36).slice(2)}`,
            id: line.id,
            name: line.name || '',
            description: line.description || '',
            quantity: line.quantity || 1,
            uom: line.uom || 'Unit',
            purpose: line.purpose || '',
            reason: line.reason || '',
            notes: line.notes || '',
        };
    }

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
            priority = config.choices.priorities.some((choice) => choice.value === 'p2')
                ? 'p2'
                : config.choices.priorities[0]?.value || 'p2';
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('material-request', rawId);
                if (detail.type !== 'material-request') {
                    loadError = 'Dokumen ini bukan permintaan material.';
                } else {
                    original = detail;
                    recordId = detail.id;
                    requestDate = detail.date || todayIso();
                    priority = detail.priority || priority;
                    reason = detail.reason || '';
                    notes = detail.notes || '';
                    lines = (detail.lines || []).map(fromLine);
                    if (!detail.can_edit) {
                        loadError = 'Dokumen ini sudah dikirim dan tidak dapat diubah.';
                    }
                }
            }
        } catch (err) {
            loadError =
                err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            if (!lines.length) lines = [newLine()];
            loading = false;
        }
    });

    $: maxLines = config?.limits.lines_max || 50;
    $: canAddLine = lines.length < maxLines;
    $: totalQuantity = lines.reduce(
        (total, line) => total + (Number(line.quantity) || 0),
        0,
    );

    function addLine() {
        if (!canAddLine) return;
        lines = [...lines, newLine()];
    }

    function removeLine(index: number) {
        const line = lines[index];
        if (!line || line.id || lines.length <= 1) return;
        lines = lines.filter((_, current) => current !== index);
    }

    async function save(submit: boolean) {
        error = '';
        if (!requestDate) {
            error = 'Tanggal permintaan wajib diisi.';
            return;
        }
        const cleaned = lines
            .filter(
                (line) =>
                    line.id ||
                    line.name.trim() ||
                    line.description.trim() ||
                    line.purpose.trim(),
            )
            .map((line) => ({
                ...(line.id ? { id: line.id } : {}),
                name: line.name.trim(),
                description: line.description.trim(),
                quantity: Number(line.quantity),
                uom: line.uom.trim() || 'Unit',
                purpose: line.purpose.trim(),
                reason: line.reason.trim(),
                notes: line.notes.trim(),
            }));
        if (!cleaned.length) {
            error = 'Tambahkan minimal satu item material.';
            return;
        }
        if (cleaned.some((line) => !line.name)) {
            error = 'Nama item wajib diisi pada setiap baris.';
            return;
        }
        if (cleaned.some((line) => !line.quantity || line.quantity <= 0)) {
            error = 'Jumlah setiap item harus lebih besar dari nol.';
            return;
        }

        submitting = true;
        const payload = {
            request_date: requestDate,
            priority,
            reason: reason.trim(),
            notes: notes.trim(),
            lines: cleaned,
            submit,
        };
        try {
            const detail = recordId
                ? await updateRequest('material-request', recordId, payload)
                : await createRequest('material-request', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/material-request`);
                return;
            }
            error = err instanceof Error ? err.message : 'Permintaan gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Permintaan Material — IT Self Service</title>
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
        <p class="eyebrow">Permintaan material</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests">Lihat aktivitas</a>
    </section>
{:else}
    <FormShell
        eyebrow="Formulir karyawan"
        title={recordId ? 'Ubah Permintaan Material' : 'Permintaan Material'}
        lede="Ajukan kebutuhan material IT dalam satu daftar. Jelaskan penggunaan setiap item agar mudah diverifikasi."
        submitLabel={recordId ? 'Simpan dan kirim' : 'Kirim permintaan'}
        draftLabel="Simpan draft"
        note="Baris yang sudah tersimpan tidak dapat dihapus dari portal. Hubungi IT jika perlu mengubah susunan item."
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
                <h2>Informasi permintaan</h2>
                <p>Tentukan tanggal dan prioritas kebutuhan.</p>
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
                <FieldRow
                    label="Prioritas"
                    forId="priority"
                    hint="Gunakan P1 hanya untuk kebutuhan mendesak."
                >
                    <select id="priority" class="input select" bind:value={priority}>
                        {#each config?.choices.priorities || [] as option}
                            <option value={option.value}>{option.label}</option>
                        {/each}
                    </select>
                </FieldRow>
            </div>
            <FieldRow label="Alasan permintaan" forId="reason">
                <textarea
                    id="reason"
                    class="input textarea"
                    rows="3"
                    maxlength="5000"
                    placeholder="Contoh: Kebutuhan operasional tim untuk bulan ini…"
                    bind:value={reason}
                ></textarea>
            </FieldRow>
        </div>

        <div class="form-block">
            <div class="form-block-head form-block-head-inline">
                <div>
                    <h2>Daftar item</h2>
                    <p>Tambahkan satu baris untuk setiap jenis material.</p>
                </div>
                <button type="button" class="btn btn-secondary btn-sm" on:click={addLine} disabled={!canAddLine}>
                    <Icon name="plus" size={14} />
                    Tambah item
                </button>
            </div>

            <div class="line-list">
                {#each lines as line, index (line.key)}
                    <div class="line-card">
                        <div class="line-card-head">
                            <span class="line-index">Item {index + 1}</span>
                            {#if line.id}
                                <span class="line-saved">Tersimpan</span>
                            {:else}
                                <button
                                    type="button"
                                    class="link-button link-danger"
                                    on:click={() => removeLine(index)}
                                    disabled={lines.length <= 1}
                                >
                                    Hapus
                                </button>
                            {/if}
                        </div>
                        <div class="field-grid">
                            <FieldRow label="Nama item" forId={`line-name-${line.key}`} required>
                                <input
                                    id={`line-name-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="160"
                                    placeholder="Contoh: Kabel HDMI 2 meter"
                                    bind:value={line.name}
                                />
                            </FieldRow>
                            <FieldRow label="Jumlah" forId={`line-qty-${line.key}`} required>
                                <div class="inline-fields">
                                    <input
                                        id={`line-qty-${line.key}`}
                                        class="input"
                                        type="number"
                                        min="0.01"
                                        step="0.01"
                                        bind:value={line.quantity}
                                    />
                                    <input
                                        class="input input-uom"
                                        type="text"
                                        maxlength="40"
                                        placeholder="Unit"
                                        bind:value={line.uom}
                                        aria-label="Satuan"
                                    />
                                </div>
                            </FieldRow>
                        </div>
                        <div class="field-grid">
                            <FieldRow label="Spesifikasi / keterangan" forId={`line-desc-${line.key}`}>
                                <input
                                    id={`line-desc-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="255"
                                    placeholder="Ukuran, tipe, atau detail lain"
                                    bind:value={line.description}
                                />
                            </FieldRow>
                            <FieldRow label="Untuk kebutuhan" forId={`line-purpose-${line.key}`}>
                                <input
                                    id={`line-purpose-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="255"
                                    placeholder="Contoh: Rapat ruang meeting"
                                    bind:value={line.purpose}
                                />
                            </FieldRow>
                        </div>
                    </div>
                {/each}
            </div>
            {#if !canAddLine}
                <p class="field-hint">Maksimal {maxLines} baris item dalam satu permintaan.</p>
            {/if}
        </div>

        <div class="form-block">
            <div class="form-block-head">
                <h2>Catatan tambahan</h2>
            </div>
            <FieldRow label="Catatan" forId="notes" hint="Opsional. Tambahkan informasi yang belum tercakup di atas.">
                <textarea
                    id="notes"
                    class="input textarea"
                    rows="3"
                    maxlength="5000"
                    bind:value={notes}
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
                <p class="eyebrow">Ringkasan</p>
                <div class="summary-row">
                    <span>Jumlah baris</span>
                    <strong>{lines.length}</strong>
                </div>
                <div class="summary-row">
                    <span>Total kuantitas</span>
                    <strong>{formatNumber(totalQuantity)}</strong>
                </div>
                <div class="summary-row">
                    <span>Prioritas</span>
                    <strong>{priority.toUpperCase()}</strong>
                </div>
                <p class="aside-hint">
                    Jumlah akhir akan diverifikasi oleh IT sebelum material disiapkan.
                </p>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Tanggal dibuat</p>
                <p class="aside-value">{formatDate(requestDate)}</p>
                <p class="aside-hint">Gunakan tombol “Simpan draft” untuk melanjutkan nanti.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
