<script lang="ts">
    import { onMount } from 'svelte';
    import { goto } from '$app/navigation';
    import { base } from '$app/paths';
    import {
        ApiError,
        createTicket,
        getConfig,
        isEmail,
        isPhone,
        type Category,
        type ContactType,
    } from '$lib/api';

    let name = '';
    let contactType: ContactType = 'email';
    let contact = '';
    let message = '';
    let category = 'other';
    let location = '';
    let assetTag = '';
    let website = '';
    let categories: Category[] = [{ code: 'other', name: 'Lainnya' }];
    let limits = { name_max: 80, contact_max: 120, message_min: 10, message_max: 5000 };
    let error = '';
    let submitting = false;
    let detailsOpen = false;
    let startedAt = 0;

    $: contactLabel = contactType === 'email' ? 'Email' : 'Nomor WhatsApp';
    $: contactPlaceholder =
        contactType === 'email' ? 'nama@perusahaan.com' : '08xxxxxxxxxx';
    $: messageLeft = limits.message_max - message.length;

    onMount(() => {
        startedAt = Date.now();
        void (async () => {
            try {
                const config = await getConfig();
                if (config.categories?.length) {
                    categories = config.categories;
                    if (!categories.some((item) => item.code === category)) {
                        category = categories[0].code;
                    }
                }
                if (config.limits) limits = config.limits;
            } catch {
                // The form still works with the local fallback category.
            }
        })();
    });

    function validate(): string {
        if (name.trim().length < 2) return 'Nama minimal 2 karakter.';
        if (contactType === 'email' && !isEmail(contact)) {
            return 'Masukkan alamat email yang valid.';
        }
        if (contactType === 'whatsapp' && !isPhone(contact)) {
            return 'Masukkan nomor WhatsApp yang valid.';
        }
        if (message.trim().length < limits.message_min) {
            return `Ceritakan masalah minimal ${limits.message_min} karakter.`;
        }
        return '';
    }

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting) return;

        error = validate();
        if (error) return;
        if (website) return;

        submitting = true;
        try {
            const result = await createTicket({
                name: name.trim(),
                contact: contact.trim(),
                contact_type: contactType,
                message: message.trim(),
                category,
                location: location.trim() || undefined,
                asset_tag: assetTag.trim() || undefined,
                website,
                form_started_at: startedAt || Date.now(),
            });
            sessionStorage.setItem('helpdesk:last-ticket', JSON.stringify(result));
            await goto(`${base}/success`);
        } catch (err) {
            error =
                err instanceof ApiError
                    ? err.message
                    : 'Tiket belum bisa dikirim. Silakan coba lagi.';
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Buat Tiket · IT Helpdesk</title>
</svelte:head>

<section class="page-shell py-8 sm:py-12">
    <div class="mx-auto max-w-2xl">
        <a href="{base}/" class="text-sm font-semibold text-slate-500 hover:text-[var(--brand)]">
            ← Kembali
        </a>

        <div class="mt-5 card p-5 sm:p-8">
            <div class="mb-6">
                <span class="eyebrow">Buat tiket</span>
                <h1 class="mt-2 text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">
                    Ceritakan masalahnya
                </h1>
                <p class="mt-2 text-sm leading-6 text-slate-500">
                    Cukup 3 isian. Tim IT akan menghubungi Anda melalui kontak yang diisi.
                </p>
            </div>

            <form onsubmit={submit} novalidate>
                <div class="space-y-5">
                    <div>
                        <label class="label" for="name">Nama</label>
                        <input
                            id="name"
                            class="input"
                            bind:value={name}
                            maxlength={limits.name_max}
                            autocomplete="name"
                            placeholder="Nama lengkap"
                            required
                        />
                    </div>

                    <div>
                        <span class="label">Kontak</span>
                        <div class="mb-2 inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1">
                            <button
                                type="button"
                                class="rounded-lg px-4 py-1.5 text-xs font-bold transition {contactType === 'email'
                                    ? 'bg-white text-[var(--brand)] shadow-sm'
                                    : 'text-slate-500'}"
                                onclick={() => (contactType = 'email')}
                            >
                                Email
                            </button>
                            <button
                                type="button"
                                class="rounded-lg px-4 py-1.5 text-xs font-bold transition {contactType === 'whatsapp'
                                    ? 'bg-white text-[var(--brand)] shadow-sm'
                                    : 'text-slate-500'}"
                                onclick={() => (contactType = 'whatsapp')}
                            >
                                WhatsApp
                            </button>
                        </div>
                        <input
                            class="input"
                            bind:value={contact}
                            maxlength={limits.contact_max}
                            autocomplete={contactType === 'email' ? 'email' : 'tel'}
                            inputmode={contactType === 'email' ? 'email' : 'tel'}
                            placeholder={contactPlaceholder}
                            aria-label={contactLabel}
                            required
                        />
                        <p class="mt-2 text-xs text-slate-400">
                            Kami pakai kontak ini untuk mengirim nomor tiket dan update.
                        </p>
                    </div>

                    <div>
                        <div class="mb-2 flex items-center justify-between gap-3">
                            <label class="label mb-0" for="message">Apa masalahnya?</label>
                            <span class="text-xs text-slate-400">{messageLeft} karakter tersisa</span>
                        </div>
                        <textarea
                            id="message"
                            class="input min-h-36 resize-y"
                            bind:value={message}
                            maxlength={limits.message_max}
                            placeholder="Contoh: Laptop tidak bisa connect ke WiFi kantor sejak pagi..."
                            required
                        ></textarea>
                    </div>

                    <div class="rounded-xl border border-slate-200 bg-slate-50/70">
                        <button
                            type="button"
                            class="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm font-semibold text-slate-700"
                            onclick={() => (detailsOpen = !detailsOpen)}
                            aria-expanded={detailsOpen}
                        >
                            <span>Tambah detail (opsional)</span>
                            <span class="text-slate-400">{detailsOpen ? '−' : '+'}</span>
                        </button>

                        {#if detailsOpen}
                            <div class="space-y-4 border-t border-slate-200 px-4 py-4">
                                <div>
                                    <span class="label">Kategori</span>
                                    <div class="flex flex-wrap gap-2">
                                        {#each categories as item}
                                            <button
                                                type="button"
                                                class="chip"
                                                class:chip-active={category === item.code}
                                                onclick={() => (category = item.code)}
                                            >
                                                {item.name}
                                            </button>
                                        {/each}
                                    </div>
                                </div>
                                <div class="grid gap-4 sm:grid-cols-2">
                                    <div>
                                        <label class="label" for="location">Lokasi / ruangan</label>
                                        <input
                                            id="location"
                                            class="input"
                                            bind:value={location}
                                            maxlength="120"
                                            placeholder="Contoh: Meeting Room Lt. 2"
                                        />
                                    </div>
                                    <div>
                                        <label class="label" for="asset-tag">Asset tag</label>
                                        <input
                                            id="asset-tag"
                                            class="input"
                                            bind:value={assetTag}
                                            maxlength="80"
                                            placeholder="Contoh: GSI-LAP-001"
                                        />
                                    </div>
                                </div>
                            </div>
                        {/if}
                    </div>

                    <div class="hp" aria-hidden="true">
                        <label for="website">Website</label>
                        <input
                            id="website"
                            bind:value={website}
                            tabindex="-1"
                            autocomplete="off"
                        />
                    </div>

                    {#if error}
                        <div
                            class="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700"
                            role="alert"
                        >
                            {error}
                        </div>
                    {/if}

                    <button type="submit" class="btn-primary w-full py-3.5 text-base" disabled={submitting}>
                        {#if submitting}
                            <svg class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                                <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="3" opacity="0.3" />
                                <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
                            </svg>
                            Mengirim...
                        {:else}
                            Kirim Tiket
                            <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                                <path d="M5 12h14M13 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
                            </svg>
                        {/if}
                    </button>

                    <p class="text-center text-[11px] leading-5 text-slate-400">
                        Dengan mengirim, Anda menyetujui data diproses untuk penanganan tiket.
                    </p>
                </div>
            </form>
        </div>
    </div>
</section>
