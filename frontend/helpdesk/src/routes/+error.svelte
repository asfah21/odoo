<script lang="ts">
    import { page } from '$app/stores';
    import { base } from '$app/paths';

    $: isNotFound = $page.status === 404;
</script>

<svelte:head>
    <title>{isNotFound ? 'Halaman tidak ditemukan' : 'Terjadi kesalahan'} — IT Helpdesk</title>
</svelte:head>

<section class="shell py-16 sm:py-24">
    <div class="mx-auto max-w-[420px]">
        <p class="mono text-[11px] leading-4 text-[var(--ink-faint)]">Galat {$page.status}</p>
        <h1 class="mt-2 text-[26px] font-semibold leading-tight">
            {isNotFound ? 'Halaman tidak ditemukan' : 'Halaman gagal dimuat'}
        </h1>
        <p class="mt-2 text-[14px] leading-6 text-[var(--ink-soft)]">
            {isNotFound
                ? 'Tautannya mungkin salah atau halaman sudah dipindahkan.'
                : 'Terjadi gangguan saat membuka halaman. Coba muat ulang atau kembali ke beranda.'}
        </p>
        <div class="mt-6 flex flex-col gap-2.5 sm:flex-row">
            <a href="{base}/" class="btn btn-primary px-5">Kembali ke beranda</a>
            <a href="{base}/track" class="btn btn-outline px-5">Lacak tiket</a>
        </div>
    </div>
</section>
