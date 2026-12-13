<script lang="ts">
    export let name = 'circle';
    export let size = 20;
    export let strokeWidth = 1.5;
    export let label = '';
</script>

<svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width={strokeWidth}
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden={label ? undefined : 'true'}
    role={label ? 'img' : undefined}
>
    {#if label}<title>{label}</title>{/if}
    {#if name === 'ticket'}
        <path d="M4 7.5A2.5 2.5 0 0 1 6.5 5h11A2.5 2.5 0 0 1 20 7.5v1a2.5 2.5 0 0 0 0 5v1a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 14.5v-1a2.5 2.5 0 0 0 0-5Z" />
        <path d="M9 5v14" />
    {:else if name === 'search'}
        <circle cx="10.8" cy="10.8" r="6.3" />
        <path d="m16 16 4 4" />
    {:else if name === 'clock'}
        <circle cx="12" cy="12" r="8" />
        <path d="M12 7.5V12l3 2" />
    {:else if name === 'laptop'}
        <rect x="4" y="5" width="16" height="11" rx="1.5" />
        <path d="M2.5 19h19" />
    {:else if name === 'key'}
        <circle cx="8.5" cy="15.5" r="3.5" />
        <path d="m11 13 8-8M16 8l2 2M18 6l2 2" />
    {:else if name === 'package'}
        <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
        <path d="M4.5 7.8 12 12l7.5-4.2M12 12v9" />
    {:else if name === 'alert'}
        <path d="M12 4 21 20H3L12 4Z" />
        <path d="M12 9v5M12 17.2v.1" />
    {:else if name === 'handover'}
        <path d="M4 8h14M15 5l3 3-3 3M20 16H6M9 13l-3 3 3 3" />
    {:else if name === 'return'}
        <path d="M4 11a8 8 0 1 1 2.3 5.7" />
        <path d="M4 5v6h6" />
    {:else if name === 'arrow-up-right'}
        <path d="M7 17 17 7M9 7h8v8" />
    {:else if name === 'arrow-right'}
        <path d="M4 12h16M14 6l6 6-6 6" />
    {:else if name === 'arrow-left'}
        <path d="M20 12H4M10 6l-6 6 6 6" />
    {:else if name === 'lock'}
        <rect x="5" y="10" width="14" height="10" rx="2" />
        <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v2" />
    {:else if name === 'user'}
        <circle cx="12" cy="8" r="3.5" />
        <path d="M5 20a7 7 0 0 1 14 0" />
    {:else if name === 'shield'}
        <path d="M12 3 20 6v5c0 4.8-3.2 8.4-8 10-4.8-1.6-8-5.2-8-10V6l8-3Z" />
        <path d="m9 12 2 2 4-4" />
    {:else if name === 'check'}
        <path d="m5 12 4 4L19 6" />
    {:else if name === 'plus'}
        <path d="M12 5v14M5 12h14" />
    {:else if name === 'x'}
        <path d="m6 6 12 12M18 6 6 18" />
    {:else if name === 'eye'}
        <path d="M2.8 12S6.3 6 12 6s9.2 6 9.2 6-3.5 6-9.2 6-9.2-6-9.2-6Z" />
        <circle cx="12" cy="12" r="2.8" />
    {:else if name === 'eye-off'}
        <path d="m3 3 18 18" />
        <path d="M10.6 6.2A10.9 10.9 0 0 1 12 6c6 0 9.5 6 9.5 6a17.4 17.4 0 0 1-3.2 3.9M6.4 7.5A16.8 16.8 0 0 0 2.5 12s3.5 6 9.5 6a10.7 10.7 0 0 0 4.2-.8" />
        <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" />
    {:else}
        <circle cx="12" cy="12" r="8" />
    {/if}
</svg>
