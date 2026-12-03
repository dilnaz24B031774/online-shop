import { Injectable, signal } from '@angular/core';

export interface Toast {
  id: number;
  text: string;
  kind: 'ok' | 'error' | 'info';
  link?: { label: string; url: string };
}

/** Short messages at the bottom of the screen ("Added to cart · Open cart"). */
@Injectable({ providedIn: 'root' })
export class ToastService {
  readonly toasts = signal<Toast[]>([]);
  private next = 0;

  show(text: string, kind: Toast['kind'] = 'ok', link?: Toast['link'], ms = 3200) {
    const toast: Toast = { id: ++this.next, text, kind, link };
    this.toasts.update(list => [...list.filter(t => t.text !== text).slice(-2), toast]);   // at most 3, no duplicates
    setTimeout(() => this.dismiss(toast.id), ms);
  }

  dismiss(id: number) {
    this.toasts.update(list => list.filter(t => t.id !== id));
  }
}
