export type ContactType = 'email' | 'whatsapp';

export interface Category {
    code: string;
    name: string;
    description?: string;
}

export interface HelpdeskConfig {
    company: string;
    categories: Category[];
    contact_types: { value: ContactType; label: string }[];
    limits: {
        name_max: number;
        contact_max: number;
        message_min: number;
        message_max: number;
    };
}

export interface CreateTicketInput {
    name: string;
    contact: string;
    contact_type: ContactType;
    message: string;
    category?: string;
    location?: string;
    asset_tag?: string;
    website?: string;
    form_started_at?: number;
}

export interface CreateTicketResponse {
    ticket_code: string;
    tracking_token: string;
    tracking_url: string;
    subject: string;
    status: string;
    estimated_response_hours?: number | false;
}

export interface TimelineEvent {
    at: string;
    label: string;
}

export interface PublicTicket {
    ticket_code: string;
    subject: string;
    status: string;
    status_code: string;
    category: string | false;
    created_at: string;
    updated_at: string;
    response_deadline: string | false;
    resolution_deadline: string | false;
    resolved_at: string | false;
    resolution: string | false;
    timeline: TimelineEvent[];
}

const API_BASE = (import.meta.env.VITE_API_BASE || '/ui/api/helpdesk').replace(/\/$/, '');

export class ApiError extends Error {
    code: string;
    status: number;

    constructor(message: string, code = 'error', status = 0) {
        super(message);
        this.name = 'ApiError';
        this.code = code;
        this.status = status;
    }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response;
    try {
        response = await fetch(`${API_BASE}${path}`, {
            ...init,
            headers: {
                Accept: 'application/json',
                ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
                ...init?.headers,
            },
        });
    } catch {
        throw new ApiError('Tidak bisa terhubung ke server. Periksa koneksi Anda.', 'network');
    }

    let payload: unknown = null;
    try {
        payload = await response.json();
    } catch {
        // Keep the generic error below.
    }

    if (!response.ok) {
        const error = payload as { error?: { code?: string; message?: string } } | null;
        throw new ApiError(
            error?.error?.message || 'Permintaan tidak dapat diproses. Coba lagi.',
            error?.error?.code || 'http_error',
            response.status,
        );
    }

    return payload as T;
}

export function getConfig(): Promise<HelpdeskConfig> {
    return request<HelpdeskConfig>('/config');
}

export function createTicket(input: CreateTicketInput): Promise<CreateTicketResponse> {
    return request<CreateTicketResponse>('/tickets', {
        method: 'POST',
        body: JSON.stringify(input),
    });
}

export function trackTicket(token: string): Promise<PublicTicket> {
    return request<PublicTicket>(`/tickets/${encodeURIComponent(token)}`);
}

export function lookupTicket(ticketCode: string, contact: string): Promise<CreateTicketResponse> {
    return request<CreateTicketResponse>('/lookup', {
        method: 'POST',
        body: JSON.stringify({ ticket_code: ticketCode, contact }),
    });
}

export function isEmail(value: string): boolean {
    return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value.trim());
}

export function isPhone(value: string): boolean {
    return /^\+?[0-9][0-9\s().-]{7,19}$/.test(value.trim());
}

export function formatDate(value: string | false | undefined): string {
    if (!value) return '-';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '-';
    return new Intl.DateTimeFormat('id-ID', {
        dateStyle: 'medium',
        timeStyle: 'short',
    }).format(date);
}
