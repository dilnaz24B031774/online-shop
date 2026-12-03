import { Injectable, signal } from '@angular/core';

const KEY = 'sauda.recent';
const MAX = 12;

/** Products the visitor opened lately, newest first. Kept only in this browser. */
@Injectable({ providedIn: 'root' })
export class RecentlyViewedService {
  readonly ids = signal<number[]>(this.read());

  add(productId: number) {
    const next = [productId, ...this.ids().filter(id => id !== productId)].slice(0, MAX);
    this.ids.set(next);
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* private mode: remember for this visit only */ }
  }

  clear() {
    this.ids.set([]);
    try { localStorage.removeItem(KEY); } catch { /* ignore */ }
  }

  private read(): number[] {
    try {
      const value = JSON.parse(localStorage.getItem(KEY) ?? '[]');
      return Array.isArray(value) ? value.filter(id => Number.isInteger(id) && id > 0).slice(0, MAX) : [];
    } catch {
      return [];
    }
  }
}
