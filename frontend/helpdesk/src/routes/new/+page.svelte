<script lang="ts">
    import { onMount, tick } from 'svelte';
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
    let errors: Record<string, string> = {};
    let formError = '';
    let submitting = false;
    let startedAt = 0;

    $: contactPlaceholder =
        contactType === 'email' ? 'nama@perusahaan.com' : '08xxxxxxxxxx';
    $: messageLeftText = new Intl.NumberFormat('id-ID').format(
        Math.max(0, limits.message_max - message.length),
    );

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

    function validate(): boolean {
        const next: Record<string, string> = {};

        if (name.trim().length < 2) {
            next.name = 'Isi nama minimal 2 karakter.';
        }
        if (contactType === 'email' && !isEmail(contact)) {
            next.contact = 'Alamat email belum valid. Contoh: nama@perusahaan.com';
        }
        if (contactType === 'whatsapp' && !isPhone(contact)) {
            next.contact = 'Nomor WhatsApp belum valid. Contoh: 081234567890';
        }
        if (message.trim().length < limits.message_min) {
            next.message = `Tulis kronologi minimal ${limits.message_min} karakter.`;
        }

        errors = next;
        formError = '';

        const firstInvalid = Object.keys(next)[0];
        if (firstInvalid) {
            document.getElementById(firstInvalid)?.focus();
            return false;
        }
        return true;
    }

    async function submit(event: SubmitEvent) {
        event.preventDefault();
        if (submitting) return;
        if (!validate()) return;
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
            sessionStorage.setItem('helpdesk:last-ticket-at', new Date().toISOString());
            await goto(`${base}/success`);
        } catch (err) {
            formError =
                err instanceof ApiError
                    ? err.message
                    : 'Tiket belum bisa dikirim. Silakan coba lagi.';
            await tick();
            document.getElementById('form-error')?.focus();
        } finally {
            submitting = false;
        }
    }
</script>

<svelte:head>
    <title>Buat tiket — IT Helpdesk</title>
</svelte:head>

<section class="shell py-8 sm:py-12">
    <a href="{base}/" class="btn-link">← Kembali</a>

    <div class="mt-6 grid gap-8 lg:grid-cols-[minmax(0,0.82fr)_minmax(0,1.18fr)] lg:items-start lg:gap-14">
        <aside class="lg:sticky lg:top-24">
            <h1 class="text-[26px] font-semibold leading-[1.2] sm:text-[30px]">Buat tiket</h1>
            <p class="mt-2.5 max-w-[38ch] text-[14px] leading-6 text-[var(--ink-soft)]">
                Tiga isian sudah cukup untuk memulai. Detail lain boleh ditambahkan kalau ada.
            </p>

            <div class="mt-7 border-t border-[var(--rule)] pt-4">
                <p class="text-[13px] font-medium">Yang perlu disiapkan</p>
                <ul
                    class="mt-2.5 list-disc space-y-2 pl-4 text-[13.5px] leading-6 text-[var(--ink-soft)] marker:text-[#a9a79c]"
                >
                    <li>Nama lengkap Anda.</li>
                    <li>Email atau nomor WhatsApp yang aktif.</li>
                    <li>Kronologi singkat: apa yang terjadi dan sejak kapan.</li>
                </ul>
            </div>

            <p class="mt-6 text-[12.5px] leading-5 text-[var(--ink-faint)]">
                Tim IT membalas pada jam kerja. Nomor tiket dan link tracking terbit segera setelah
                formulir dikirim.
            </p>
        </aside>

        <form class="panel px-5 py-1 sm:px-6" onsubmit={submit} novalidate>
            <div class="divide-y divide-[var(--rule)]">
                <div class="py-5">
                    <label class="field-label" for="name">Nama</label>
                    <input
                        id="name"
                        name="name"
                        class="input"
                        bind:value={name}
                        maxlength={limits.name_max}
                        autocomplete="name"
                        placeholder="Nama lengkap"
                        aria-invalid={errors.name ? 'true' : undefined}
                        aria-describedby={errors.name ? 'name-error' : undefined}
                        required
                    />
                    {#if errors.name}
                        <p id="name-error" class="field-error">{errors.name}</p>
                    {/if}
                </div>

                <div class="py-5">
                    <p class="field-label" id="contact-type-label">Kontak</p>

                    <div class="flex gap-2" role="group" aria-labelledby="contact-type-label">
                        <label class="radio-option" data-checked={contactType === 'email'}>
                            <input
                                type="radio"
                                name="contact_type"
                                value="email"
                                bind:group={contactType}
                                class="sr-only"
                            />
                            <span class="radio-dot" aria-hidden="true"></span>
                            Email
                        </label>
                        <label class="radio-option" data-checked={contactType === 'whatsapp'}>
                            <input
                                type="radio"
                                name="contact_type"
                                value="whatsapp"
                                bind:group={contactType}
                                class="sr-only"
                            />
                            <span class="radio-dot" aria-hidden="true"></span>
                            WhatsApp
                        </label>
                    </div>

                    <label class="field-label mt-3" for="contact">
                        {contactType === 'email' ? 'Alamat email' : 'Nomor WhatsApp'}
                    </label>
                    <input
                        id="contact"
                        name="contact"
                        class="input"
                        type={contactType === 'email' ? 'email' : 'tel'}
                        inputmode={contactType === 'email' ? 'email' : 'tel'}
                        autocomplete={contactType === 'email' ? 'email' : 'tel'}
                        spellcheck="false"
                        bind:value={contact}
                        maxlength={limits.contact_max}
                        placeholder={contactPlaceholder}
                        aria-invalid={errors.contact ? 'true' : undefined}
                        aria-describedby={errors.contact ? 'contact-error' : 'contact-hint'}
                        required
                    />
                    {#if errors.contact}
                        <p id="contact-error" class="field-error">{errors.contact}</p>
                    {:else}
                        <p id="contact-hint" class="field-hint">
                            Dipakai untuk mengirim nomor tiket dan kabar terbaru.
                        </p>
                    {/if}
                </div>

                <div class="py-5">
                    <label class="field-label" for="message">Kronologi masalah</label>
                    <textarea
                        id="message"
                        name="message"
                        class="input min-h-[150px] resize-y"
                        bind:value={message}
                        maxlength={limits.message_max}
                        placeholder="Contoh: laptop tidak bisa terhubung ke WiFi kantor sejak pagi…"
                        aria-invalid={errors.message ? 'true' : undefined}
                        aria-describedby={errors.message ? 'message-error' : 'message-hint message-count'}
                        required
                    ></textarea>
                    <div class="mt-1.5 flex items-start justify-between gap-3">
                        <div class="min-w-0">
                            {#if errors.message}
                                <p id="message-error" class="field-error mt-0">{errors.message}</p>
                            {:else}
                                <p id="message-hint" class="field-hint mt-0">
                                    Sebutkan perangkat, lokasi, dan pesan error kalau ada.
                                </p>
                            {/if}
                        </div>
                        <span
                            id="message-count"
                            class="mono shrink-0 text-[11px] leading-5 text-[var(--ink-faint)]"
                            >Sisa {messageLeftText}</span
                        >
                    </div>
                </div>

                <div class="py-5">
                    <details class="group">
                        <summary
                            class="flex cursor-pointer list-none items-center justify-between gap-3 text-[13.5px] font-medium text-[var(--ink)] [&::-webkit-details-marker]:hidden"
                        >
                            <span>
                                Detail tambahan
                                <span class="font-normal text-[var(--ink-faint)]">(opsional)</span>
                            </span>
                            <span class="mono w-4 text-center text-[15px] leading-none text-[var(--ink-faint)]" aria-hidden="true">
                                <span class="group-open:hidden">+</span>
                                <span class="hidden group-open:inline">−</span>
                            </span>
                        </summary>

                        <div class="space-y-5 pt-5">
                            <div>
                                <p class="field-label" id="category-label">Kategori</p>
                                <div class="grid gap-2 sm:grid-cols-2" role="group" aria-labelledby="category-label">
                                    {#each categories as item}
                                        <label class="card-option" data-checked={category === item.code}>
                                            <input
                                                type="radio"
                                                name="category"
                                                value={item.code}
                                                bind:group={category}
                                                class="sr-only"
                                            />
                                            <span class="radio-dot mt-0.5" aria-hidden="true"></span>
                                            <span class="leading-5">{item.name}</span>
                                        </label>
                                    {/each}
                                </div>
                            </div>

                            <div class="grid gap-4 sm:grid-cols-2">
                                <div>
                                    <label class="field-label" for="location">Lokasi atau ruangan</label>
                                    <input
                                        id="location"
                                        name="location"
                                        class="input"
                                        autocomplete="off"
                                        spellcheck="false"
                                        bind:value={location}
                                        maxlength="120"
                                        placeholder="Contoh: Meeting Room Lt. 2"
                                    />
                                </div>
                                <div>
                                    <label class="field-label" for="asset-tag">Asset tag</label>
                                    <input
                                        id="asset-tag"
                                        name="asset_tag"
                                        class="input mono text-[15px]"
                                        autocomplete="off"
                                        spellcheck="false"
                                        bind:value={assetTag}
                                        maxlength="80"
                                        placeholder="Contoh: GSI-LAP-001"
                                    />
                                </div>
                            </div>
                        </div>
                    </details>
                </div>

                <div class="hp" aria-hidden="true">
                    <label for="website">Website</label>
                    <input id="website" name="website" bind:value={website} tabindex="-1" autocomplete="off" />
                </div>

                <div class="py-5">
                    {#if formError}
                        <div
                            id="form-error"
                            class="mb-4 rounded-[3px] border border-[#e2c2bc] bg-[var(--danger-soft)] px-3.5 py-3 text-[13.5px] font-medium text-[var(--danger)]"
                            role="alert"
                            tabindex="-1"
                        >
                            {formError}
                        </div>
                    {/if}

                    <button type="submit" class="btn btn-primary w-full" disabled={submitting}>
                        {#if submitting}
                            <svg class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                                <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="2.5" opacity="0.35" />
                                <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" />
                            </svg>
                            Mengirim…
                        {:else}
                            Kirim tiket
                        {/if}
                    </button>

                    <p class="mt-3 text-center text-[12px] leading-5 text-[var(--ink-faint)]">
                        Data yang Anda kirim dipakai untuk menangani tiket ini.
                    </p>
                </div>
            </div>
        </form>
    </div>
</section>
