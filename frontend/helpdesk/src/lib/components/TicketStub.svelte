<script lang="ts">
    import { formatDate } from '$lib/api';
    import StatusBadge from './StatusBadge.svelte';

    export let code = '';
    export let subject = '';
    export let status = '';
    export let statusCode = '';
    export let createdAt: string | false | undefined = '';
    export let caption = '';
    export let prominent = false;
</script>

<div>
    <article class="stub">
        <div class="stub-head mono">
            <span>IT Helpdesk</span>
            <span class="text-white/55">GSI</span>
        </div>

        <div class="px-5 pt-4">
            <p class="mono text-[11px] leading-4 text-[var(--ink-faint)]">Nomor tiket</p>
            <p
                class="mono mt-1 break-all font-medium leading-5 text-[var(--ink)] {prominent
                    ? 'text-[17px]'
                    : 'text-[14px]'}"
                translate="no"
            >
                {code || 'Belum terbit'}
            </p>

            {#if subject}
                <p class="mt-3 line-clamp-3 text-[14.5px] leading-6 text-[var(--ink)]">
                    {subject}
                </p>
            {/if}
        </div>

        <div class="stub-perf mt-4 flex items-end justify-between gap-3 px-5 py-3.5">
            <div class="min-w-0">
                <p class="mono text-[11px] leading-4 text-[var(--ink-faint)]">Dibuat</p>
                <p class="mono mt-0.5 text-[11.5px] leading-4 text-[var(--ink-soft)]">
                    {createdAt ? formatDate(createdAt) : '—'}
                </p>
            </div>
            {#if status}
                <StatusBadge code={statusCode} label={status} />
            {/if}
        </div>
    </article>

    {#if caption}
        <p class="mono mt-2.5 text-center text-[11px] leading-4 text-[var(--ink-faint)]">
            {caption}
        </p>
    {/if}
</div>
