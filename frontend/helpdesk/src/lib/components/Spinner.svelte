<script lang="ts">
    export let label = 'Memuat…';
</script>

<span class="inline-flex items-center gap-2 text-[13.5px] text-[var(--ink-soft)]" role="status">
    <svg
        class="h-4 w-4 animate-spin text-[var(--ink-faint)]"
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
    >
        <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="2.5" opacity="0.25" />
        <path
            d="M21 12a9 9 0 0 0-9-9"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
        />
    </svg>
    {label}
</span>
