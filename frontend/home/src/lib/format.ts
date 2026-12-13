export function formatDate(value: string | false | null | undefined): string {
    if (!value) return '-';
    const raw = value.length === 10 ? `${value}T00:00:00` : value;
    const date = new Date(raw);
    if (Number.isNaN(date.getTime())) return '-';
    return new Intl.DateTimeFormat('id-ID', {
        dateStyle: 'medium',
    }).format(date);
}

export function formatDateTime(value: string | false | null | undefined): string {
    if (!value) return '-';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '-';
    return new Intl.DateTimeFormat('id-ID', {
        dateStyle: 'medium',
        timeStyle: 'short',
    }).format(date);
}

export function todayIso(): string {
    const now = new Date();
    const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 10);
}

export function stateTone(state: string): string {
    if (state === 'draft') return 'pending';
    if (state === 'submitted') return 'assigned';
    if (state === 'approved') return 'resolved';
    if (state === 'partially_fulfilled') return 'in_progress';
    if (
        state === 'fulfilled' ||
        state === 'signed' ||
        state === 'confirmed' ||
        state === 'resolved' ||
        state === 'returned'
    ) {
        return 'resolved';
    }
    if (state === 'rejected') return 'cancelled';
    return 'closed';
}

export function stateLabel(
    state: string,
    fallback = '',
    options: { type?: string; isOfficer?: boolean } = {},
): string {
    if (options.type === 'damage-report' && state === 'draft' && !options.isOfficer) {
        return 'Menunggu Konfirmasi IT';
    }
    const labels: Record<string, string> = {
        draft: 'Draft',
        submitted: 'Terkirim',
        approved: 'Disetujui',
        partially_fulfilled: 'Terpenuhi Sebagian',
        fulfilled: 'Selesai',
        signed: 'Ditandatangani',
        confirmed: 'Dikonfirmasi',
        resolved: 'Selesai',
        returned: 'Dikembalikan',
        rejected: 'Ditolak',
    };
    return labels[state] || fallback || state;
}

export function formatNumber(value: number | null | undefined): string {
    if (value === null || value === undefined || Number.isNaN(value)) return '0';
    return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 }).format(value);
}
