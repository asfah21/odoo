export type RequestType =
    | 'asset-request'
    | 'account-request'
    | 'material-request'
    | 'damage-report'
    | 'handover'
    | 'item-handover'
    | 'asset-return';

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
        conditions: Choice[];
        item_types: Choice[];
        return_item_types: Choice[];
    };
    types: {
        value: RequestType;
        label: string;
        submittable: boolean;
        officer_only: boolean;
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
    db: string;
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

export interface AccessoryLine {
    id: number;
    name: string;
    quantity: number;
    condition: string;
    condition_label: string;
    serial_number: string;
}

export interface ItemHandoverLine {
    id: number;
    item_type: string;
    item_type_label: string;
    asset: AssetInfo | null;
    consumable: {
        id: number;
        label: string;
        name: string;
        qty_available: number;
        uom: string;
    } | null;
    quantity: number;
    notes: string;
    item_display: string;
    qty_available: number;
    uom: string;
}

export interface AssetReturnLine {
    id: number;
    item_type: string;
    item_type_label: string;
    asset: AssetInfo | null;
    consumable: {
        id: number;
        label: string;
        name: string;
        qty_available: number;
        uom: string;
    } | null;
    name: string;
    quantity: number;
    condition: string;
    condition_label: string;
    serial_number: string;
    notes: string;
    source_type: string;
    source_reference: string;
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
    can_download_excel: boolean;
    officer_only?: boolean;
    has_signature?: boolean;
    sender?: Employee | null;
    receiver?: Employee | null;
    accessories?: AccessoryLine[];
    item_lines?: ItemHandoverLine[];
    return_lines?: AssetReturnLine[];
    total_items?: number;
    total_consumable_qty?: number;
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
            error?.error?.message || 'Permintaan tidak dapat diproses. Coba lagi.',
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

export function signRequest(
    type: RequestType,
    id: number,
    signature: string,
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/${type}/${id}/sign`,
        {
            method: 'POST',
            body: JSON.stringify({ signature }),
        },
        { csrf: true },
    );
}

export function requestAction(
    type: RequestType,
    id: number,
    action: string,
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/${type}/${id}/action`,
        {
            method: 'POST',
            body: JSON.stringify({ action }),
        },
        { csrf: true },
    );
}

export function loadReturnItems(id: number): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/asset-return/${id}/load-items`,
        { method: 'POST', body: JSON.stringify({}) },
        { csrf: true },
    );
}

export function updateReturnLines(
    id: number,
    lines: { id: number; condition?: string; notes?: string }[],
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/asset-return/${id}/lines`,
        {
            method: 'POST',
            body: JSON.stringify({ lines }),
        },
        { csrf: true },
    );
}

export function fulfillMaterialRequest(
    id: number,
    lines: { id: number; qty_to_fulfill: number }[],
): Promise<RequestDetail> {
    return request<RequestDetail>(
        `/requests/material-request/${id}/fulfill`,
        {
            method: 'POST',
            body: JSON.stringify({ lines }),
        },
        { csrf: true },
    );
}

export async function downloadRequestExcel(
    type: RequestType,
    id: number,
    name: string,
): Promise<void> {
    let response: Response;
    try {
        response = await fetch(`${API_BASE}/requests/${type}/${id}/excel`, {
            headers: {
                Accept:
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            },
            credentials: 'same-origin',
        });
    } catch {
        throw new ApiError(
            'Tidak bisa mengunduh Excel. Periksa koneksi Anda.',
            'network',
        );
    }
    if (!response.ok) {
        let message = 'Excel tidak dapat dibuat.';
        let code = 'excel_error';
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
    const contentType = response.headers.get('content-type') || '';
    if (
        contentType &&
        !/spreadsheetml|octet-stream|application\/zip/i.test(contentType)
    ) {
        throw new ApiError(
            'Server mengembalikan file yang bukan Excel. Periksa sesi login atau template export.',
            'excel_invalid',
            response.status,
        );
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${name.replace(/[\\/:*?"<>|]+/g, '_')}.xlsx`;
    link.rel = 'noopener';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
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
