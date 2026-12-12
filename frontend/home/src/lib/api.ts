export type RequestType =
    | 'asset-request'
    | 'account-request'
    | 'material-request'
    | 'damage-report';

export interface Choice {
    value: string;
    label: string;
}

export interface HomeConfig {
    app_name: string;
    company: string;
    api_base: string;
    ticket_base: string;
    limits: {
        reason_max: number;
        notes_max: number;
        lines_max: number;
    };
    choices: {
        account_types: Choice[];
        damage_types: Choice[];
        priorities: Choice[];
    };
    types: {
        value: RequestType;
        label: string;
        submittable: boolean;
    }[];
}

export interface OdooUser {
    id: number;
    name: string;
    login: string;
    email: string;
}

export interface Employee {
    id: number;
    name: string;
    department: string;
    job_title: string;
}

export interface SessionInfo {
    authenticated: boolean;
    user: OdooUser | null;
    employee: Employee | null;
    is_officer: boolean;
    is_manager: boolean;
    csrf_token: string | false;
}

export interface LookupOption {
    id: number;
    label: string;
    sublabel?: string;
    meta?: Record<string, unknown>;
}

export interface AssetInfo {
    id: number;
    label: string;
    name: string;
    asset_tag: string;
    serial: string;
    state: string;
    state_label: string;
    condition: string;
    condition_label: string;
    employee: string;
    unit: string;
}

export interface MaterialLine {
    id?: number;
    name: string;
    description: string;
    quantity: number;
    uom: string;
    purpose: string;
    reason: string;
    notes: string;
    qty_fulfilled?: number;
    qty_remaining?: number;
    fulfillment_status?: string;
    fulfillment_status_label?: string;
}

export interface RequestListItem {
    type: RequestType;
    type_label: string;
    id: number;
    name: string;
    state: string;
    state_label: string;
    date: string | false;
    employee: Employee | null;
    department: string;
    summary: string;
    created_at: string | false;
}

export interface RequestDetail {
    type: RequestType;
    type_label: string;
    id: number;
    name: string;
    state: string;
    state_label: string;
    date: string | false;
    employee: Employee | null;
    department: string;
    created_at: string | false;
    updated_at: string | false;
    can_edit: boolean;
    can_download_pdf: boolean;
    category?: { id: number; name: string } | null;
    reason?: string;
    account_type?: string;
    account_type_label?: string;
    priority?: string;
    priority_label?: string;
    notes?: string;
    lines?: MaterialLine[];
    asset?: AssetInfo | null;
    damage_type?: string;
    damage_type_label?: string;
    description?: string;
    action_taken?: string;
    approvals?: {
        verified_by: string;
        known_by: string;
        approved_by: string;
    };
}

export interface RequestListResponse {
    type: RequestType | 'all';
    scope: string;
    items: RequestListItem[];
    counts: Partial<Record<RequestType, number>>;
    total: number;
}

const API_BASE = (import.meta.env.VITE_API_BASE || '/ui/api/home').replace(/\/$/, '');

let csrfToken: string | false = false;

export function setCsrfToken(token: string | false | null | undefined) {
    csrfToken = token || false;
}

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

async function request<T>(
    path: string,
    init: RequestInit = {},
    options: { csrf?: boolean } = {},
): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set('Accept', 'application/json');
    if (init.body) {
        headers.set('Content-Type', 'application/json');
    }
    const method = (init.method || 'GET').toUpperCase();
    if (options.csrf && method !== 'GET' && method !== 'HEAD' && csrfToken) {
        headers.set('X-CSRF-Token', csrfToken);
    }

    let response: Response;
    try {
        response = await fetch(`${API_BASE}${path}`, {
            ...init,
            headers,
            credentials: 'same-origin',
        });
    } catch {
        throw new ApiError(
            'Tidak bisa terhubung ke server. Periksa koneksi Anda.',
            'network',
        );
    }

    let payload: unknown = null;
    try {
        payload = await response.json();
    } catch {
        // Keep the generic error below.
    }

    if (!response.ok) {
        const error = payload as {
            error?: { code?: string; message?: string };
        } | null;
        throw new ApiError(
            error?.error?.message || 'Terjadi kesalahan. Silakan coba lagi.',
            error?.error?.code || 'http_error',
            response.status,
        );
    }

    return payload as T;
}

export function getConfig(): Promise<HomeConfig> {
    return request<HomeConfig>('/config');
}

export function getSession(): Promise<SessionInfo> {
    return request<SessionInfo>('/session');
}

export function lookup(
    path: string,
    query = '',
    extra: Record<string, string> = {},
): Promise<{ items: LookupOption[] }> {
    const params = new URLSearchParams({ ...extra });
    if (query) params.set('q', query);
    return request<{ items: LookupOption[] }>(`${path}?${params.toString()}`);
}

export function listRequests(params: {
    type?: string;
    scope?: string;
    limit?: number;
    offset?: number;
} = {}): Promise<RequestListResponse> {
    const query = new URLSearchParams();
    if (params.type) query.set('type', params.type);
    if (params.scope) query.set('scope', params.scope);
    if (params.limit) query.set('limit', String(params.limit));
    if (params.offset) query.set('offset', String(params.offset));
    return request<RequestListResponse>(`/requests?${query.toString()}`);
}

export function getRequest(type: RequestType, id: number): Promise<RequestDetail> {
    return request<RequestDetail>(`/requests/${type}/${id}`);
}

export function createRequest(
    type: RequestType,
    payload: Record<string, unknown>,
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/${type}`,
        {
            method: 'POST',
            body: JSON.stringify(payload),
        },
        { csrf: true },
    );
}

export function updateRequest(
    type: RequestType,
    id: number,
    payload: Record<string, unknown>,
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/${type}/${id}`,
        {
            method: 'PATCH',
            body: JSON.stringify(payload),
        },
        { csrf: true },
    );
}

export function submitRequest(type: RequestType, id: number): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/${type}/${id}/submit`,
        { method: 'POST', body: JSON.stringify({}) },
        { csrf: true },
    );
}

export async function downloadRequestPdf(
    type: RequestType,
    id: number,
    name: string,
): Promise<void> {
    let response: Response;
    try {
        response = await fetch(`${API_BASE}/requests/${type}/${id}/pdf`, {
            headers: { Accept: 'application/pdf' },
            credentials: 'same-origin',
        });
    } catch {
        throw new ApiError(
            'Tidak bisa mengunduh PDF. Periksa koneksi Anda.',
            'network',
        );
    }
    if (!response.ok) {
        let message = 'PDF tidak dapat dibuat.';
        let code = 'pdf_error';
        try {
            const payload = (await response.json()) as {
                error?: { code?: string; message?: string };
            };
            message = payload?.error?.message || message;
            code = payload?.error?.code || code;
        } catch {
            // Keep fallback.
        }
        throw new ApiError(message, code, response.status);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${name.replace(/[\\/:*?"<>|]+/g, '_')}.pdf`;
    link.rel = 'noopener';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
