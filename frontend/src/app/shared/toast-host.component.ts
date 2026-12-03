import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';

import { ToastService } from '../core/toast.service';

@Component({
  selector: 'app-toast-host',
  template: `
    <div class="stack" aria-live="polite" aria-atomic="false">
      @for (t of toasts.toasts(); track t.id) {
        <div class="toast" [class]="'toast ' + t.kind" role="status">
          <span class="dot" aria-hidden="true">
            @if (t.kind === 'error') { ! } @else { <svg viewBox="0 0 24 24"><path d="m5 12 4 4L19 6"/></svg> }
          </span>
          <span class="text">{{ t.text }}</span>
          @if (t.link) { <a [href]="t.link.url" (click)="open($event, t.id, t.link.url)">{{ t.link.label }} →</a> }
          <button type="button" class="close" (click)="toasts.dismiss(t.id)" aria-label="×">×</button>
        </div>
      }
    </div>
  `,
  styles: [`
    .stack { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); z-index: 70; display: flex; flex-direction: column;
      gap: 8px; width: min(440px, calc(100vw - 24px)); pointer-events: none; }
    .toast { pointer-events: auto; display: flex; align-items: center; gap: .65rem; padding: .7rem .8rem .7rem .75rem; border-radius: 14px;
      background: var(--green-900, #0e3b2e); color: #fff; box-shadow: 0 12px 30px -12px rgba(0,0,0,.45); font-size: .88rem;
      animation: pop .22s cubic-bezier(.3,1.4,.5,1); }
    .toast.error { background: #8f2a22; }
    .dot { width: 24px; height: 24px; flex: none; border-radius: 50%; display: grid; place-items: center; background: rgba(255,255,255,.16);
      font-weight: 800; }
    .dot svg { width: 15px; height: 15px; fill: none; stroke: #f6c25b; stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; }
    .text { flex: 1; }
    a { color: #f6c25b; font-weight: 700; white-space: nowrap; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .close { border: 0; background: none; color: rgba(255,255,255,.7); font-size: 1.2rem; line-height: 1; cursor: pointer; padding: 0 .2rem; }
    @keyframes pop { from { opacity: 0; transform: translateY(10px) scale(.97); } to { opacity: 1; transform: none; } }
    /* phones: above the tab bar and left of the round assistant button */
    @media (max-width: 720px) { .stack { left: 10px; right: 74px; width: auto; transform: none; bottom: calc(82px + env(safe-area-inset-bottom)); } }
    @media (prefers-reduced-motion: reduce) { .toast { animation: none; } }
  `],
})
export class ToastHostComponent {
  readonly toasts = inject(ToastService);
  private router = inject(Router);

  open(event: MouseEvent, id: number, url: string) {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;   // let the browser open a new tab
    event.preventDefault();
    this.toasts.dismiss(id);
    this.router.navigateByUrl(url);
  }
}
