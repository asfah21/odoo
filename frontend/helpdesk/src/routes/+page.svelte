<script lang="ts">
    import { base } from '$app/paths';
    import TicketStub from '$lib/components/TicketStub.svelte';
</script>

<svelte:head>
    <title>IT Helpdesk — laporkan masalah IT tanpa login</title>
</svelte:head>

<section class="border-b border-[var(--rule)]">
    <div class="shell grid gap-10 py-12 sm:py-16 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)] lg:items-center lg:gap-16 lg:py-20">
        <div>
            <h1 class="max-w-[20ch] text-[31px] font-semibold leading-[1.14] tracking-[-0.022em] sm:text-[38px] lg:text-[44px]">
                Laporkan masalah IT dalam satu halaman.
            </h1>
            <p class="mt-4 max-w-[48ch] text-[15px] leading-7 text-[var(--ink-soft)]">
                Isi nama, kontak, dan kronologi masalahnya. Tim IT menghubungi Anda melalui kontak
                tersebut, dan status penanganan bisa dipantau kapan saja lewat link tracking.
            </p>

            <div class="mt-7 flex flex-col gap-2.5 sm:flex-row">
                <a href="{base}/new" class="btn btn-primary px-6">Buat tiket</a>
                <a href="{base}/track" class="btn btn-outline px-6">Lacak tiket</a>
            </div>

            <p class="mt-5 text-[13px] leading-5 text-[var(--ink-faint)]">
                Tidak perlu login atau memasang aplikasi.
            </p>
        </div>

        <div class="w-full max-w-[360px] justify-self-center lg:max-w-none lg:justify-self-end lg:-rotate-[1.2deg]">
            <TicketStub
                code="00042/II/TKT/GSI-IT/2026"
                subject="Laptop tidak bisa terhubung ke WiFi kantor sejak pagi."
                status="Menunggu"
                statusCode="new"
                createdAt="2026-12-11T08:20:00+07:00"
                caption="Contoh tiket"
            />
        </div>
    </div>
</section>

<section class="shell py-12 sm:py-16">
    <div class="max-w-[640px]">
        <h2 class="text-[19px] font-semibold leading-7">Setelah tiket dikirim</h2>
        <p class="mt-1.5 text-[14px] leading-6 text-[var(--ink-soft)]">
            Alurnya sama untuk setiap tiket, dari laporan masuk sampai selesai.
        </p>

        <ol class="mt-6 border-t border-[var(--rule)]">
            <li class="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-4 border-b border-[var(--rule)] py-5">
                <span class="mono pt-0.5 text-[12px] leading-5 text-[var(--ink-faint)]">01</span>
                <div>
                    <p class="text-[14.5px] font-medium leading-6">Nomor tiket dan link tracking langsung terbit.</p>
                    <p class="mt-1 text-[13.5px] leading-6 text-[var(--ink-soft)]">
                        Keduanya tampil di halaman berikutnya dan dikirim ke kontak yang Anda isi.
                        Simpan link-nya, tidak perlu akun untuk membukanya.
                    </p>
                </div>
            </li>
            <li class="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-4 border-b border-[var(--rule)] py-5">
                <span class="mono pt-0.5 text-[12px] leading-5 text-[var(--ink-faint)]">02</span>
                <div>
                    <p class="text-[14.5px] font-medium leading-6">Tim IT membaca laporan dan menindaklanjuti.</p>
                    <p class="mt-1 text-[13.5px] leading-6 text-[var(--ink-soft)]">
                        Kalau perlu detail tambahan, tim menghubungi Anda lewat email atau WhatsApp
                        yang dicantumkan.
                    </p>
                </div>
            </li>
            <li class="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-4 border-b border-[var(--rule)] py-5">
                <span class="mono pt-0.5 text-[12px] leading-5 text-[var(--ink-faint)]">03</span>
                <div>
                    <p class="text-[14.5px] font-medium leading-6">Status berubah di halaman tracking.</p>
                    <p class="mt-1 text-[13.5px] leading-6 text-[var(--ink-soft)]">
                        Buka link tracking kapan saja untuk melihat perkembangan terakhir dan catatan
                        penyelesaian.
                    </p>
                </div>
            </li>
        </ol>
    </div>
</section>
