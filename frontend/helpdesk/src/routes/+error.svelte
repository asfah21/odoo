<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';

    $: isNotFound = $page.status === 404;
</script>

<svelte:head>
    <title>{isNotFound ? 'Halaman tidak ditemukan' : 'Terjadi kesalahan'} — IT Helpdesk</title>
</svelte:head>

<section class="shell py-12 sm:py-16">
    <div class="card card-pad mx-auto max-w-[480px] sm:p-8">
        <p class="text-[12px] font-semibold text-[var(--muted)]">{$page.status}</p>
        <h1 class="mt-2 text-[24px] font-bold leading-tight">
            {isNotFound ? 'Halaman tidak ditemukan' : 'Halaman gagal dimuat'}
        </h1>
        <p class="mt-1.5 text-[14px] leading-6 text-[var(--muted)]">
            {isNotFound
                ? 'Linknya mungkin salah atau halaman sudah dipindah.'
                : 'Coba muat ulang sebentar lagi.'}
        </p>
        <div class="mt-5 flex flex-wrap gap-2">
            <a href="{base}/" class="btn btn-primary">Ke beranda</a>
            <a href="{base}/track" class="btn btn-secondary">Lacak tiket</a>
        </div>
    </div>
</section>
