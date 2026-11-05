import { useCallback, useEffect, useState, useSyncExternalStore } from 'react';
import { api, DataError } from './client';
import type { Meta, PlaceSummary } from './types';

export type Resource<T> =
  | { status: 'loading'; data: undefined; error: undefined; retry: () => void }
  | { status: 'ready'; data: T; error: undefined; retry: () => void }
  | { status: 'error'; data: undefined; error: DataError; retry: () => void };

function toDataError(e: unknown): DataError {
  return e instanceof DataError ? e : new DataError(String(e), 'format');
}

/** 한 번 받은 자료(키별). 같은 키를 다시 그리면 첫 렌더부터 준비됨으로 돌려준다(목록↔상세 왕복 때 깜박임 없음). */
const resolved = new Map<string, unknown>();

/** Promise를 화면 상태로 바꾼다. key가 바뀌거나 다시 시도하면 다시 읽는다(읽은 파일은 client가 기억한다). */
export function useResource<T>(key: string | null, load: () => Promise<T>): Resource<T> {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{ token: string; data?: T; error?: DataError } | null>(null);
  const token = `${key ?? ''}#${attempt}`;
  useEffect(() => {
    if (key === null) return;
    let alive = true;
    load().then(
      (data) => {
        resolved.set(key, data);
        if (alive) setState({ token, data });
      },
      (e: unknown) => alive && setState({ token, error: toDataError(e) }),
    );
    return () => {
      alive = false;
    };
  }, [token]); // load는 key로 대표된다
  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  if ((!state || state.token !== token) && key !== null && attempt === 0 && resolved.has(key)) {
    return { status: 'ready', data: resolved.get(key) as T, error: undefined, retry };
  }
  if (!state || state.token !== token) return { status: 'loading', data: undefined, error: undefined, retry };
  if (state.error) return { status: 'error', data: undefined, error: state.error, retry };
  return { status: 'ready', data: state.data as T, error: undefined, retry };
}

export function useMeta() {
  return useResource<Meta>('meta', api.meta);
}

export function usePlaces() {
  return useResource<PlaceSummary[]>('index', () => api.index().then((i) => i.places));
}

/** CSS 미디어 질의. 화면 폭에 따라 같은 URL을 다르게 배치한다(블루프린트 5.3). */
export function useMedia(query: string): boolean {
  const subscribe = useCallback(
    (cb: () => void) => {
      const m = window.matchMedia(query);
      m.addEventListener('change', cb);
      return () => m.removeEventListener('change', cb);
    },
    [query],
  );
  return useSyncExternalStore(subscribe, () => window.matchMedia(query).matches, () => false);
}

export const DESKTOP = '(min-width: 1024px)';
export const PHONE = '(max-width: 639.98px)';

export function useReducedMotion(): boolean {
  return useMedia('(prefers-reduced-motion: reduce)');
}
