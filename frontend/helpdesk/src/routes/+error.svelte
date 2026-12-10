<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';
</script>

<svelte:head>
    <title>Halaman tidak ditemukan · IT Helpdesk</title>
</svelte:head>

<section class="page-shell py-16">
    <div class="mx-auto max-w-lg card p-8 text-center">
        <p class="text-5xl font-black text-[var(--brand)]">{$page.status}</p>
        <h1 class="mt-3 text-xl font-bold text-slate-900">Halaman tidak ditemukan</h1>
        <p class="mt-2 text-sm text-slate-500">
            Tautan mungkin salah atau halaman sudah dipindahkan.
        </p>
        <a href="{base}/" class="btn-primary mt-6">Kembali ke Beranda</a>
    </div>
</section>
