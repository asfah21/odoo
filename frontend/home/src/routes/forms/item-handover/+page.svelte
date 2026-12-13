<script lang="ts">
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import FormShell from '$lib/components/FormShell.svelte';
    import FieldRow from '$lib/components/FieldRow.svelte';
    import Icon from '$lib/components/Icon.svelte';
    import SearchSelect from '$lib/components/SearchSelect.svelte';
    import Spinner from '$lib/components/Spinner.svelte';
    import {
        ApiError,
        createRequest,
        getConfig,
        getRequest,
        updateRequest,
        type Employee,
        type HomeConfig,
        type ItemHandoverLine,
        type LookupOption,
    } from '$lib/api';
    import { requireSession, redirectToLogin, session } from '$lib/session';
    import { todayIso } from '$lib/format';

    interface EditableItem {
        key: string;
        id?: number;
        item_type: string;
        asset: LookupOption | null;
        consumable: LookupOption | null;
        quantity: number;
        notes: string;
    }

    let loading = true;
    let notOfficer = false;
    let loadError = '';
    let error = '';
    let submitting = false;
    let config: HomeConfig | null = null;
    let recordId: number | null = null;
    let handoverDate = todayIso();
    let notes = '';
    let sender: LookupOption | null = null;
    let receiver: LookupOption | null = null;
    let items: EditableItem[] = [];

    function employeeOption(employee: Employee | null | undefined): LookupOption | null {
        if (!employee) return null;
        return {
            id: employee.id,
            label: employee.name,
            sublabel: [employee.department, employee.job_title].filter(Boolean).join(' • '),
        };
    }

    function assetOption(line: ItemHandoverLine): LookupOption | null {
        if (!line.asset) return null;
        return {
            id: line.asset.id,
            label: line.asset.label,
            sublabel: [line.asset.asset_tag, line.asset.serial].filter(Boolean).join(' • '),
            meta: line.asset as unknown as Record<string, unknown>,
        };
    }

    function consumableOption(line: ItemHandoverLine): LookupOption | null {
        if (!line.consumable) return null;
        return {
            id: line.consumable.id,
            label: line.consumable.label,
            sublabel: `${line.consumable.qty_available} ${line.consumable.uom} tersedia`,
        };
    }

    function newItem(): EditableItem {
        return {
            key: `new-${Date.now()}-${Math.random().toString(36).slice(2)}`,
            item_type: 'asset',
            asset: null,
            consumable: null,
            quantity: 1,
            notes: '',
        };
    }

    function fromLine(line: ItemHandoverLine): EditableItem {
        return {
            key: `line-${line.id}`,
            id: line.id,
            item_type: line.item_type,
            asset: assetOption(line),
            consumable: consumableOption(line),
            quantity: line.quantity || 1,
            notes: line.notes || '',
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
            config = await getConfig();
            if (!sender && state.employee) sender = employeeOption(state.employee);
            const rawId = Number($page.url.searchParams.get('id'));
            if (Number.isInteger(rawId) && rawId > 0) {
                const detail = await getRequest('item-handover', rawId);
                if (detail.type !== 'item-handover') {
                    loadError = 'Dokumen ini bukan Serah Terima Item.';
                } else if (!detail.can_edit) {
                    loadError = 'Dokumen ini sudah ditandatangani dan tidak dapat diubah.';
                } else {
                    recordId = detail.id;
                    handoverDate = detail.date || todayIso();
                    notes = detail.notes || '';
                    sender = employeeOption(detail.sender);
                    receiver = employeeOption(detail.receiver);
                    items = (detail.item_lines || []).map(fromLine);
                }
            }
        } catch (err) {
            loadError = err instanceof Error ? err.message : 'Formulir tidak dapat dimuat.';
        } finally {
            if (!items.length) items = [newItem()];
            loading = false;
        }
    });

    function addItem() {
        if (items.length >= 100) return;
        items = [...items, newItem()];
    }

    function removeItem(index: number) {
        const line = items[index];
        if (!line || line.id || items.length <= 1) return;
        items = items.filter((_, current) => current !== index);
    }

    function setItemType(line: EditableItem, value: string) {
        line.item_type = value;
        if (value === 'asset') {
            line.consumable = null;
            line.quantity = 1;
        } else {
            line.asset = null;
        }
        items = [...items];
    }

    async function save() {
        error = '';
        if (!sender) {
            error = 'Pilih karyawan pengirim.';
            return;
        }
        if (!receiver) {
            error = 'Pilih karyawan penerima.';
            return;
        }
        if (!handoverDate) {
            error = 'Tanggal serah terima wajib diisi.';
            return;
        }
        const cleaned = items
            .filter(
                (line) =>
                    line.id ||
                    line.asset ||
                    line.consumable ||
                    line.notes.trim() ||
                    line.quantity !== 1,
            )
            .map((line) => ({
                ...(line.id ? { id: line.id } : {}),
                item_type: line.item_type,
                asset_id: line.item_type === 'asset' ? line.asset?.id : null,
                consumable_id: line.item_type === 'consumable' ? line.consumable?.id : null,
                quantity: line.item_type === 'asset' ? 1 : Number(line.quantity),
                notes: line.notes.trim(),
            }));
        if (!cleaned.length) {
            error = 'Tambahkan minimal satu item.';
            return;
        }
        if (
            cleaned.some(
                (line) =>
                    (line.item_type === 'asset' && !line.asset_id) ||
                    (line.item_type === 'consumable' && !line.consumable_id),
            )
        ) {
            error = 'Lengkapi aset atau bahan habis pakai pada setiap baris.';
            return;
        }
        if (
            cleaned.some(
                (line) =>
                    line.item_type === 'consumable' &&
                    (!line.quantity || line.quantity <= 0),
            )
        ) {
            error = 'Jumlah bahan habis pakai harus lebih besar dari nol.';
            return;
        }

        submitting = true;
        const payload = {
            sender_id: sender.id,
            receiver_id: receiver.id,
            handover_date: handoverDate,
            notes: notes.trim(),
            lines: cleaned,
        };
        try {
            const detail = recordId
                ? await updateRequest('item-handover', recordId, payload)
                : await createRequest('item-handover', payload);
            goto(`${base}/requests/${detail.type}/${detail.id}`);
        } catch (err) {
            if (err instanceof ApiError && err.status === 401) {
                redirectToLogin(`${base}/forms/item-handover`);
                return;
            }
            error = err instanceof Error ? err.message : 'Serah terima gagal disimpan.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Serah Terima Item · IT Self Service</title>
</svelte:head>

{#if loading}
    <section class="frame form-loading"><Spinner label="Menyiapkan formulir…" /></section>
{:else if notOfficer}
    <section class="frame empty-page">
        <p class="eyebrow">Khusus tim IT</p>
        <h1>Akses terbatas</h1>
        <p class="empty-lede">
            Formulir Serah Terima Item hanya dapat digunakan oleh tim IT.
        </p>
        <a class="btn btn-secondary" href="{base}/">Kembali ke beranda</a>
    </section>
{:else if loadError}
    <section class="frame empty-page">
        <p class="eyebrow">Serah terima item</p>
        <h1>Formulir tidak dapat dibuka</h1>
        <p class="empty-lede">{loadError}</p>
        <a class="btn btn-secondary" href="{base}/requests?scope=all">Lihat antrean</a>
    </section>
{:else}
    <FormShell
        title={recordId ? 'Ubah Serah Terima Item' : 'Serah Terima Item'}
        lede="Catat serah terima beberapa aset atau bahan habis pakai dalam satu dokumen, lalu tanda tangani di halaman detail."
        submitLabel={recordId ? 'Simpan perubahan' : 'Simpan dan buka detail'}
        note="Dokumen disimpan sebagai draf. Penetapan aset dan stok baru diproses setelah tanda tangan dikonfirmasi."
        {submitting}
        {error}
        onSubmit={save}
    >
        <div class="form-block">
            <div class="form-block-head">
                <h2>Pihak serah terima</h2>
                <p>Pilih pengirim dan penerima dari data karyawan.</p>
            </div>
            <div class="field-grid">
                <FieldRow label="Pengirim" forId="item-sender" required>
                    <SearchSelect
                        id="item-sender"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama pengirim…"
                        selected={sender}
                        onSelect={(option) => (sender = option)}
                        required
                    />
                </FieldRow>
                <FieldRow label="Penerima" forId="item-receiver" required>
                    <SearchSelect
                        id="item-receiver"
                        endpoint="/lookups/employees"
                        placeholder="Cari nama penerima…"
                        selected={receiver}
                        onSelect={(option) => (receiver = option)}
                        required
                    />
                </FieldRow>
            </div>
            <div class="field-grid">
                <FieldRow label="Tanggal serah terima" forId="item-date" required>
                    <input
                        id="item-date"
                        class="input"
                        type="date"
                        bind:value={handoverDate}
                        required
                    />
                </FieldRow>
                <FieldRow label="Catatan" forId="item-notes">
                    <input
                        id="item-notes"
                        class="input"
                        type="text"
                        maxlength="5000"
                        bind:value={notes}
                    />
                </FieldRow>
            </div>
        </div>

        <div class="form-block">
            <div class="form-block-head form-block-head-inline">
                <div>
                    <h2>Daftar item</h2>
                    <p>Tambahkan aset atau bahan habis pakai yang diserahterimakan.</p>
                </div>
                <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    on:click={addItem}
                    disabled={items.length >= 100}
                >
                    <Icon name="plus" size={14} />
                    Tambah item
                </button>
            </div>

            <div class="line-list">
                {#each items as line, index (line.key)}
                    <div class="line-card">
                        <div class="line-card-head">
                            <span class="line-index">Item {index + 1}</span>
                            {#if line.id}
                                <span class="line-saved">Tersimpan</span>
                            {:else}
                                <button
                                    type="button"
                                    class="link-button link-danger"
                                    on:click={() => removeItem(index)}
                                    disabled={items.length <= 1}
                                >
                                    Hapus
                                </button>
                            {/if}
                        </div>
                        <div class="field-grid">
                            <FieldRow label="Jenis item" forId={`item-type-${line.key}`} required>
                                <select
                                    id={`item-type-${line.key}`}
                                    class="input select"
                                    value={line.item_type}
                                    on:change={(event) =>
                                        setItemType(line, (event.currentTarget as HTMLSelectElement).value)}
                                >
                                    {#each config?.choices.item_types || [] as option}
                                        <option value={option.value}>{option.label}</option>
                                    {/each}
                                </select>
                            </FieldRow>
                            {#if line.item_type === 'asset'}
                                <FieldRow label="Aset" forId={`item-asset-${line.key}`} required>
                                    <SearchSelect
                                        id={`item-asset-${line.key}`}
                                        endpoint="/lookups/assets"
                                        extra={{ scope: 'all' }}
                                        placeholder="Cari aset…"
                                        selected={line.asset}
                                        onSelect={(option) => {
                                            line.asset = option;
                                            items = [...items];
                                        }}
                                        required
                                    />
                                </FieldRow>
                            {:else}
                                <FieldRow label="Bahan habis pakai" forId={`item-consumable-${line.key}`} required>
                                    <SearchSelect
                                        id={`item-consumable-${line.key}`}
                                        endpoint="/lookups/consumables"
                                        placeholder="Cari bahan habis pakai…"
                                        selected={line.consumable}
                                        onSelect={(option) => {
                                            line.consumable = option;
                                            items = [...items];
                                        }}
                                        required
                                    />
                                </FieldRow>
                            {/if}
                        </div>
                        <div class="field-grid">
                            {#if line.item_type === 'consumable'}
                                <FieldRow label="Jumlah" forId={`item-qty-${line.key}`} required>
                                    <input
                                        id={`item-qty-${line.key}`}
                                        class="input"
                                        type="number"
                                        min="0.01"
                                        step="0.01"
                                        bind:value={line.quantity}
                                    />
                                </FieldRow>
                            {:else}
                                <div></div>
                            {/if}
                            <FieldRow label="Catatan item" forId={`item-line-notes-${line.key}`}>
                                <input
                                    id={`item-line-notes-${line.key}`}
                                    class="input"
                                    type="text"
                                    maxlength="5000"
                                    bind:value={line.notes}
                                />
                            </FieldRow>
                        </div>
                    </div>
                {/each}
            </div>
        </div>

        <svelte:fragment slot="aside">
            <div class="aside-card">
                <p class="eyebrow">Alur dokumen</p>
                <ol class="flow-list">
                    <li><span>1</span><div><strong>Simpan draf</strong><small>Lengkapi penerima dan item.</small></div></li>
                    <li><span>2</span><div><strong>Tanda tangan</strong><small>Penerima menandatangani di halaman detail.</small></div></li>
                    <li><span>3</span><div><strong>Proses</strong><small>Penetapan aset dan stok bahan habis pakai dijalankan.</small></div></li>
                </ol>
            </div>
            <div class="aside-card aside-card-soft">
                <p class="aside-label">Catatan</p>
                <p class="aside-hint">Baris yang sudah tersimpan tidak dapat dihapus dari portal.</p>
            </div>
        </svelte:fragment>
    </FormShell>
{/if}
