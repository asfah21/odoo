import { get, writable } from 'svelte/store';
import { getSession, setCsrfToken, type SessionInfo } from './api';

export interface SessionState {
    loading: boolean;
    authenticated: boolean;
    user: SessionInfo['user'];
    employee: SessionInfo['employee'];
    is_officer: boolean;
    is_manager: boolean;
    csrf_token: string | false;
    db: string;
    error: string;
}

const emptyState: SessionState = {
    loading: true,
    authenticated: false,
    user: null,
    employee: null,
    is_officer: false,
    is_manager: false,
    csrf_token: false,
    db: '',
    error: '',
};

export const session = writable<SessionState>({ ...emptyState });

let loadedOnce = false;
let inFlight: Promise<SessionState> | null = null;

function applyInfo(info: SessionInfo): SessionState {
    setCsrfToken(info.csrf_token);
    return {
        loading: false,
        authenticated: info.authenticated,
        user: info.user,
        employee: info.employee,
        is_officer: info.is_officer,
        is_manager: info.is_manager,
        csrf_token: info.csrf_token,
        db: info.db || '',
        error: '',
    };
}

export async function loadSession(force = false): Promise<SessionState> {
    if (inFlight) return inFlight;
    if (loadedOnce && !force) return get(session);

    inFlight = getSession()
        .then((info) => {
            const state = applyInfo(info);
            session.set(state);
            loadedOnce = true;
            return state;
        })
        .catch((error: unknown) => {
            const state: SessionState = {
                ...emptyState,
                loading: false,
                error:
                    error instanceof Error
                        ? error.message
                        : 'Sesi Odoo tidak dapat dimuat.',
            };
            session.set(state);
            return state;
        })
        .finally(() => {
            inFlight = null;
        });

    return inFlight;
}

export function safeRedirectPath(path?: string): string {
    if (path && path.startsWith('/ui/home')) return path;
    if (typeof window !== 'undefined') {
        const current = `${window.location.pathname}${window.location.search}`;
        if (current.startsWith('/ui/home')) return current;
    }
    return '/ui/home';
}

export function redirectToLogin(path?: string): void {
    if (typeof window === 'undefined') return;
    const target = safeRedirectPath(path);
    window.location.assign(
        `/ui/home/login?redirect=${encodeURIComponent(target)}`,
    );
}

export async function requireSession(path?: string): Promise<SessionState> {
    const state = await loadSession();
    if (!state.authenticated) {
        redirectToLogin(path);
    }
    return state;
}

export function logout(): void {
    if (typeof window === 'undefined') return;
    window.location.assign(
        `/web/session/logout?redirect=${encodeURIComponent('/ui/home')}`,
    );
}

export function sessionDisplayName(state: SessionState): string {
    return state.employee?.name || state.user?.name || '';
}
