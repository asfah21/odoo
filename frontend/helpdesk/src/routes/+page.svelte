<script lang="ts">
    import { base } from '$app/paths';
</script>

<svelte:head>
    <title>IT Helpdesk · Bantuan IT tanpa login</title>
</svelte:head>

<section class="surface-gradient">
    <div class="page-shell py-14 sm:py-20">
        <div class="mx-auto max-w-3xl text-center">
            <span class="eyebrow">IT Support</span>
            <h1 class="mt-4 text-4xl font-black tracking-tight text-slate-900 sm:text-5xl">
                Butuh bantuan IT?
            </h1>
            <p class="mx-auto mt-4 max-w-xl text-base leading-7 text-slate-600 sm:text-lg">
                Buat tiket dalam hitungan detik. Tidak perlu login, cukup isi nama,
                kontak, dan ceritakan masalahnya.
            </p>

            <div class="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
                <a href="{base}/new" class="btn-primary px-7 py-3.5 text-base">
                    Buat Tiket
                    <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                        <path d="M5 12h14M13 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                </a>
                <a href="{base}/track" class="btn-secondary px-7 py-3.5 text-base">
                    Lacak Tiket
                </a>
            </div>

            <div class="mt-8 flex flex-wrap justify-center gap-2 text-xs font-semibold text-slate-500">
                <span class="rounded-full border border-slate-200 bg-white px-3 py-1.5">Tanpa login</span>
                <span class="rounded-full border border-slate-200 bg-white px-3 py-1.5">3 isian saja</span>
                <span class="rounded-full border border-slate-200 bg-white px-3 py-1.5">Mobile friendly</span>
            </div>
        </div>

        <div class="mx-auto mt-12 grid max-w-3xl gap-4 sm:grid-cols-3">
            <div class="card p-5">
                <p class="text-sm font-bold text-slate-900">Cepat</p>
                <p class="mt-1 text-sm leading-6 text-slate-500">Form singkat, langsung masuk ke tim IT.</p>
            </div>
            <div class="card p-5">
                <p class="text-sm font-bold text-slate-900">Transparan</p>
                <p class="mt-1 text-sm leading-6 text-slate-500">Pantau status tiket lewat link tracking.</p>
            </div>
            <div class="card p-5">
                <p class="text-sm font-bold text-slate-900">Tanpa akun</p>
                <p class="mt-1 text-sm leading-6 text-slate-500">Tidak perlu mengingat password Odoo.</p>
            </div>
        </div>
    </div>
</section>
