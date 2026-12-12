<script lang="ts">
    import { onDestroy, onMount } from 'svelte';

    export let onChange: (value: string) => void = () => {};
    export let disabled = false;
    export let label = 'Tanda tangan';

    let canvas: HTMLCanvasElement;
    let wrap: HTMLDivElement;
    let drawing = false;
    let hasInk = false;

    function setupCanvas() {
        if (!canvas || !wrap) return;
        const ratio = Math.max(1, window.devicePixelRatio || 1);
        const width = wrap.clientWidth || 560;
        const height = 190;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        const context = canvas.getContext('2d');
        if (!context) return;
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
        context.fillStyle = '#ffffff';
        context.fillRect(0, 0, width, height);
        context.strokeStyle = '#103525';
        context.lineWidth = 2.4;
        context.lineCap = 'round';
        context.lineJoin = 'round';
        hasInk = false;
    }

    function point(event: PointerEvent) {
        const rect = canvas.getBoundingClientRect();
        return {
            x: ((event.clientX - rect.left) / rect.width) * (canvas.width / Math.max(1, window.devicePixelRatio || 1)),
            y: ((event.clientY - rect.top) / rect.height) * (canvas.height / Math.max(1, window.devicePixelRatio || 1)),
        };
    }

    function start(event: PointerEvent) {
        if (disabled || !canvas) return;
        event.preventDefault();
        canvas.setPointerCapture?.(event.pointerId);
        drawing = true;
        const context = canvas.getContext('2d');
        if (!context) return;
        const p = point(event);
        context.beginPath();
        context.moveTo(p.x, p.y);
    }

    function move(event: PointerEvent) {
        if (!drawing || disabled || !canvas) return;
        event.preventDefault();
        const context = canvas.getContext('2d');
        if (!context) return;
        const p = point(event);
        context.lineTo(p.x, p.y);
        context.stroke();
    }

    function end(event?: PointerEvent) {
        if (!drawing || !canvas) return;
        drawing = false;
        if (event && canvas.hasPointerCapture?.(event.pointerId)) {
            canvas.releasePointerCapture(event.pointerId);
        }
        hasInk = true;
        onChange(canvas.toDataURL('image/png'));
    }

    function clear() {
        setupCanvas();
        onChange('');
    }

    function handleResize() {
        if (!hasInk) setupCanvas();
    }

    onMount(() => {
        setupCanvas();
        window.addEventListener('resize', handleResize);
    });

    onDestroy(() => {
        window.removeEventListener('resize', handleResize);
    });
</script>

<div class="signature-pad" class:disabled>
    <div class="signature-head">
        <div>
            <p class="eyebrow">Persetujuan</p>
            <p class="signature-label">{label}</p>
        </div>
        <button type="button" class="btn btn-secondary btn-sm" on:click={clear} {disabled}>
            Hapus
        </button>
    </div>
    <div class="signature-canvas-wrap" bind:this={wrap}>
        <canvas
            bind:this={canvas}
            class="signature-canvas"
            aria-label={label}
            on:pointerdown={start}
            on:pointermove={move}
            on:pointerup={(event) => end(event)}
            on:pointercancel={() => end()}
            on:pointerleave={() => {
                if (drawing) end();
            }}
        ></canvas>
        {#if !hasInk}
            <div class="signature-placeholder" aria-hidden="true">
                Tanda tangan di sini
            </div>
        {/if}
    </div>
    <p class="signature-hint">Gunakan mouse atau jari. Tanda tangan akan disimpan saat dokumen dikonfirmasi.</p>
</div>
