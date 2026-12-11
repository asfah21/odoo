<script lang="ts">
    import { base } from '$app/paths';
    import LookupForm from '$lib/components/LookupForm.svelte';

    const steps = [
        { title: 'Kirim laporan', text: 'Isi form singkat, tanpa akun.' },
        { title: 'Kami tindak lanjuti', text: 'Tim IT menghubungi Anda kalau perlu detail.' },
        { title: 'Pantau status', text: 'Buka link tracking kapan saja.' },
    ];
</script>

<svelte:head>
    <title>IT Helpdesk GSI</title>
</svelte:head>

<section class="shell py-8 sm:py-10">
    <div class="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
            <h1 class="text-[27px] font-bold leading-tight tracking-[-0.02em] sm:text-[32px]">
                Ada masalah IT?
            </h1>
            <p class="mt-1.5 max-w-[52ch] text-[14.5px] leading-6 text-[var(--muted)]">
                Buat tiket dan tim IT akan menghubungi Anda. Tanpa login.
            </p>
        </div>
        <div class="flex flex-wrap gap-2">
            <a href="{base}/new" class="btn btn-primary">Buat tiket</a>
            <a href="{base}/track" class="btn btn-secondary">Lacak tiket</a>
        </div>
    </div>

    <div class="mt-6 grid gap-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <section class="card card-pad" aria-labelledby="cara-kerja">
            <h2 id="cara-kerja" class="text-[15px] font-bold">Cara kerjanya</h2>

            <ol class="mt-4 divide-y divide-[var(--line)]">
                {#each steps as step, index}
                    <li class="flex gap-3.5 py-4 first:pt-0 last:pb-0">
                        <span
                            class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[var(--primary-soft)] text-[12px] font-bold text-[var(--primary)]"
                            aria-hidden="true">{index + 1}</span
                        >
                        <div>
                            <p class="text-[13.5px] font-semibold leading-5">{step.title}</p>
                            <p class="mt-0.5 text-[13px] leading-5 text-[var(--muted)]">
                                {step.text}
                            </p>
                        </div>
                    </li>
                {/each}
            </ol>
        </section>

        <aside class="card card-pad" aria-labelledby="sudah-lapor">
            <h2 id="sudah-lapor" class="text-[15px] font-bold">Sudah pernah lapor?</h2>
            <p class="mt-1 text-[13px] leading-5 text-[var(--muted)]">
                Masukkan nomor tiket dan kontak Anda.
            </p>
            <div class="mt-4">
                <LookupForm />
            </div>
        </aside>
    </div>

    <p class="mt-4 text-[12.5px] leading-5 text-[var(--muted)]">
        Nomor tiket ada di email konfirmasi.
    </p>
</section>
