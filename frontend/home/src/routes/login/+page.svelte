<script lang="ts">
    import '$lib/login.css';
    import { onMount } from 'svelte';
    import { base } from '$app/paths';
    import { page } from '$app/stores';
    import { goto } from '$app/navigation';
    import Spinner from '$lib/components/Spinner.svelte';
    import { loadSession } from '$lib/session';

    const errorMessages: Record<string, string> = {
        invalid: 'Email/username atau password salah. Silakan coba lagi.',
        db: 'Database Odoo tidak ditemukan. Hubungi administrator.',
        error: 'Login gagal diproses. Silakan coba lagi.',
    };

    let loading = true;
    let error = '';
    let csrfToken = '';
    let db = '';
    let target = '/ui/home';

    function safeTarget(value: string | null): string {
        if (value && value.startsWith('/ui/home') && !value.startsWith('/ui/home/login')) {
            return value;
        }
        return '/ui/home';
    }

    onMount(async () => {
        target = safeTarget($page.url.searchParams.get('redirect'));
        const state = await loadSession();
        if (state.authenticated) {
            goto(target);
            return;
        }

        const queryError = $page.url.searchParams.get('error');
        if (queryError) {
            error = errorMessages[queryError] || 'Login gagal. Silakan coba lagi.';
        }
        if (state.error && !error) {
            error = state.error;
        }

        csrfToken = state.csrf_token || '';
        db = state.db || '';
        if (!csrfToken && !error) {
            error = 'Sesi login tidak dapat dimulai. Muat ulang halaman lalu coba lagi.';
        }
        loading = false;
    });
</script>

<svelte:head>
    <title>Masuk — IT Self Service</title>
</svelte:head>

<div class="login-page">
    <section class="login-brand" aria-label="Tentang portal">
        <a class="login-logo" href="{base}/" aria-label="Kembali ke IT Self Service">
            <span class="login-logo-mark" aria-hidden="true">IT</span>
            <span class="login-logo-word">Self Service</span>
        </a>

        <div class="login-brand-copy">
            <p class="login-kicker">Portal layanan IT • PT GSI</p>
            <h1>Satu pintu untuk <span>kebutuhan IT Anda.</span></h1>
            <p class="login-brand-lede">
                Masuk dengan akun Odoo untuk membuka formulir internal,
                memantau status, dan mengelola dokumen IT.
            </p>
            <ul class="login-points">
                <li>Formulir aset, akun, material, dan laporan kerusakan</li>
                <li>Riwayat dokumen dan unduhan PDF/Excel</li>
                <li>Workflow serah terima dan pengembalian aset</li>
            </ul>
        </div>

        <p class="login-brand-foot">Layanan IT • PT GSI Site Wolo</p>
    </section>

    <section class="login-panel">
        <div class="login-card">
            <div class="login-card-head">
                <span class="login-card-mark" aria-hidden="true">IT</span>
                <div>
                    <p class="login-eyebrow">Portal internal</p>
                    <h2>Masuk ke IT Self Service</h2>
                </div>
            </div>

            {#if loading}
                <div class="login-loading"><Spinner label="Menyiapkan sesi login…" /></div>
            {:else}
                {#if error}
                    <div class="alert alert-error login-error" role="alert">{error}</div>
                {/if}

                <form
                    class="login-form"
                    method="post"
                    action="/ui/api/home/login"
                    autocomplete="on"
                >
                    <input type="hidden" name="csrf_token" value={csrfToken} />
                    <input type="hidden" name="db" value={db} />
                    <input type="hidden" name="redirect" value={target} />
                    <input type="hidden" name="type" value="password" />

                    <div class="login-field">
                        <label for="login">Email / Username</label>
                        <input
                            id="login"
                            class="input"
                            type="text"
                            name="login"
                            placeholder="Email atau username"
                            autocomplete="username"
                            autocapitalize="off"
                            required
                        />
                    </div>

                    <div class="login-field">
                        <label for="password">Password</label>
                        <input
                            id="password"
                            class="input"
                            type="password"
                            name="password"
                            placeholder="Masukkan password"
                            autocomplete="current-password"
                            required
                            maxlength="4096"
                        />
                    </div>

                    <button
                        type="submit"
                        class="btn btn-primary login-submit"
                        disabled={loading || !csrfToken}
                    >
                        Masuk ke portal
                    </button>
                </form>

                <div class="login-back">
                    <a href="{base}/">← Kembali ke portal</a>
                </div>
            {/if}
        </div>
    </section>
</div>
