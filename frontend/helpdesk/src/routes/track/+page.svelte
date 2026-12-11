<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/LookupForm.svelte';
</script>

<svelte:head>
    <title>Lacak tiket — IT Helpdesk</title>
</svelte:head>

<section class="shell py-8 sm:py-10">
    <nav aria-label="Breadcrumb" class="text-[12.5px] leading-5 text-[var(--muted)]">
        <a href="{base}/" class="hover:text-[var(--text)]">Beranda</a>
        <span class="mx-1.5 text-[var(--line-strong)]" aria-hidden="true">/</span>
        <span class="font-medium text-[var(--text)]">Lacak tiket</span>
    </nav>

    <h1 class="mt-2 text-[26px] font-bold leading-tight tracking-[-0.02em] sm:text-[30px]">
        Lacak tiket
    </h1>
    <p class="mt-1.5 max-w-[50ch] text-[14px] leading-6 text-[var(--muted)]">
        Masukkan nomor tiket dan kontak yang dipakai saat melapor.
    </p>

    <div class="mt-5 grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div class="card card-pad">
            <LookupForm wide />
        </div>

        <aside class="card card-pad">
            <h2 class="text-[14px] font-bold">Lupa nomor tiket?</h2>
            <ul
                class="mt-3 list-disc space-y-2.5 pl-4 text-[13px] leading-5 text-[var(--muted)] marker:text-[#b6c2d2]"
            >
                <li>Nomor tiket ada di email konfirmasi.</li>
                <li>Pakai kontak yang sama seperti saat melapor.</li>
                <li>Link dari email bisa dibuka langsung, tanpa isi form.</li>
            </ul>
        </aside>
    </div>
</section>
