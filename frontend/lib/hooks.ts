"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, getToken } from "./api";
import type { Me } from "./types";

/** Kirgan foydalanuvchi. Kirmagan bo'lsa yoki roli mos kelmasa — kirish sahifasiga. */
export function useMe(roles?: Me["role"][]) {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState("");
  const rolesKey = roles?.join(",") ?? "";

  const reload = useCallback(async () => {
    try {
      setMe(await api<Me>("auth/me"));
    } catch (e) {
      if (e instanceof ApiError && (e.status === 401 || e.status === 403)) router.replace("/");
      else setError(e instanceof Error ? e.message : "Xatolik");
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/");
      return;
    }
    reload();
  }, [reload, router]);

  useEffect(() => {
    if (me && rolesKey && !rolesKey.split(",").includes(me.role)) router.replace("/");
  }, [me, rolesKey, router]);

  return { me, setMe, error, reload };
}

/** Bir martalik GET so'rov (yuklanmoqda / xato holatlari bilan). */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(Boolean(path));

  const load = useCallback(async () => {
    if (!path) return;
    setLoading(true);
    setError("");
    try {
      setData(await api<T>(path));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, setData, error, loading, reload: load };
}

/** AI natijasi tayyor bo'lguncha so'rab turish (status: pending/processing → done/failed). */
export function usePoll<T extends { status: string }>(path: string | null, intervalMs = 1500, maxTries = 60) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const tries = useRef(0);

  useEffect(() => {
    if (!path) return;
    let stop = false;
    let timer: ReturnType<typeof setTimeout>;
    tries.current = 0;
    setData(null);
    setError("");
    const tick = async () => {
      try {
        const res = await api<T>(path);
        if (stop) return;
        setData(res);
        if (res.status === "done" || res.status === "failed") return;
      } catch (e) {
        if (stop) return;
        setError(e instanceof Error ? e.message : "Xatolik");
        return;
      }
      tries.current += 1;
      if (tries.current >= maxTries) {
        setError("Javob kechikyapti. Birozdan keyin tarixdan qarang.");
        return;
      }
      timer = setTimeout(tick, intervalMs);
    };
    tick();
    return () => {
      stop = true;
      clearTimeout(timer);
    };
  }, [path, intervalMs, maxTries]);

  return { data, error };
}
