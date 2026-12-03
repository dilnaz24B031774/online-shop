import { Component, DestroyRef, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { DeliveryService, DeliveryTracking, isDeliveryPoint } from '../core/delivery.service';
import { I18nService } from '../core/i18n.service';
import { TRACKING_COPY } from '../core/tracking-copy';
import { DeliveryMapComponent } from './delivery-map.component';

const EXTRA = {
  en: { full: 'Open full screen', live: 'Live', hide: 'Hide map', show: 'Show map' },
  ru: { full: 'На весь экран', live: 'В реальном времени', hide: 'Скрыть карту', show: 'Показать карту' },
  kk: { full: 'Толық экран', live: 'Тікелей', hide: 'Картаны жасыру', show: 'Картаны көрсету' },
};

/**
 * The delivery of one order right inside the page (My orders, the "thank you" screen):
 * status, courier, arrival estimate and the map, refreshed every 15 seconds while the order is on its way.
 */
@Component({
  selector: 'app-live-delivery',
  imports: [RouterLink, DeliveryMapComponent],
  template: `
    @if (tracking(); as t) {
      <section class="live" [class.moving]="active()" [attr.aria-label]="copy().mapTitle">
        <header>
          <span class="icon" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M3 6h11v11H3zM14 10h4l3 3v4h-7M7 19a2 2 0 1 0 0-.01M17 19a2 2 0 1 0 0-.01"/></svg>
          </span>
          <div class="state">
            <strong>{{ state()?.title }}</strong>
            <small>{{ state()?.text }}</small>
          </div>
          @if (active()) { <span class="live-dot"><i></i>{{ extra().live }}</span> }
        </header>

        @if (t.courier || eta()) {
          <div class="facts">
            @if (t.courier; as c) {
              <span class="courier"><b>{{ c.name.slice(0, 1).toUpperCase() }}</b>{{ c.name }}
                @if (phone(); as href) { <a [href]="href" class="call">{{ c.phone }}</a> }</span>
            }
            @if (eta(); as e) { <span class="eta">{{ copy().latestEstimate }}: <strong>{{ e }}</strong></span> }
          </div>
        }

        @if (hasMap()) {
          @if (open()) {
            <div class="map"><app-delivery-map [position]="courier()" [destination]="t.destination" [courierName]="t.courier?.name ?? ''" /></div>
          }
          <div class="actions">
            <button type="button" class="link" (click)="open.set(!open())">{{ open() ? extra().hide : extra().show }}</button>
            <a [routerLink]="['/orders', orderId(), 'tracking']" class="link">{{ extra().full }} ↗</a>
          </div>
        }
      </section>
    }
  `,
  styles: [`
    :host { display: block; margin-top: 1rem; }
    .live { border: 1px solid var(--line); border-radius: 14px; background: var(--soft); overflow: hidden; }
    .live.moving { border-color: color-mix(in srgb, var(--green-700) 35%, var(--line)); background: var(--surface); }
    header { display: flex; align-items: flex-start; gap: .75rem; padding: .9rem 1rem; }
    .icon { width: 38px; height: 38px; flex: none; border-radius: 11px; display: grid; place-items: center; background: var(--green-50); color: var(--green-700); }
    .icon svg { width: 21px; height: 21px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .state { flex: 1; min-width: 0; }
    .state strong { display: block; font-size: .92rem; }
    .state small { display: block; color: var(--muted); font-size: .78rem; line-height: 1.5; margin-top: .15rem; }
    .live-dot { display: inline-flex; align-items: center; gap: .35rem; font-size: .7rem; font-weight: 700; color: var(--green-700);
      background: var(--green-50); border-radius: 999px; padding: .25rem .55rem; white-space: nowrap; }
    .live-dot i { width: 7px; height: 7px; border-radius: 50%; background: #2fb67c; animation: pulse 1.6s infinite; }
    @keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(47,182,124,.5); } 70% { box-shadow: 0 0 0 7px rgba(47,182,124,0); } 100% { box-shadow: none; } }
    .facts { display: flex; flex-wrap: wrap; gap: .5rem 1.2rem; padding: 0 1rem .8rem 3.8rem; font-size: .82rem; }
    .courier { display: inline-flex; align-items: center; gap: .45rem; }
    .courier b { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-size: .72rem;
      background: var(--green-700); color: #fff; }
    .call { margin-left: .3rem; color: var(--green-700); font-weight: 600; }
    .eta strong { color: var(--green-700); }
    .map { height: 300px; border-top: 1px solid var(--line); }
    .map app-delivery-map { height: 100%; min-height: 0; }
    .actions { display: flex; justify-content: space-between; gap: 1rem; padding: .6rem 1rem; border-top: 1px solid var(--line); font-size: .8rem; }
    .link { border: 0; background: none; padding: 0; color: var(--green-700); font: 600 .8rem var(--font-body); cursor: pointer; text-decoration: none; }
    .link:hover { text-decoration: underline; }
    @media (max-width: 560px) { .facts { padding-left: 1rem; } .map { height: 260px; } }
    @media (prefers-reduced-motion: reduce) { .live-dot i { animation: none; } }
  `],
})
export class LiveDeliveryComponent {
  readonly orderId = input.required<number>();
  /** open the map right away (My orders: for an order that is on its way) */
  readonly startOpen = input(true);
  private readonly api = inject(DeliveryService);
  private readonly i = inject(I18nService);
  readonly copy = computed(() => TRACKING_COPY[this.i.lang()]);
  readonly extra = computed(() => EXTRA[this.i.lang()]);
  readonly tracking = signal<DeliveryTracking | null>(null);
  readonly open = signal(true);
  private readonly now = signal(Date.now());
  private request?: Subscription;
  private timer?: ReturnType<typeof setTimeout>;

  readonly stale = computed(() => {
    const t = this.tracking();
    if (!t || t.order_status !== 'shipped' || !isDeliveryPoint(t.position)) return t?.status === 'stale';
    const at = t.position_updated_at ?? t.updated_at;
    const time = at ? new Date(at).getTime() : NaN;
    return t.status === 'stale' || (t.source === 'gps' && (!Number.isFinite(time) || this.now() - time > 120_000));
  });
  readonly active = computed(() => this.tracking()?.status === 'active' && !this.stale());
  readonly courier = computed(() => (this.active() ? this.tracking()?.position ?? null : null));
  readonly hasMap = computed(() => isDeliveryPoint(this.courier()) || isDeliveryPoint(this.tracking()?.destination));
  readonly state = computed(() => {
    const t = this.tracking();
    return t ? this.copy().states[this.stale() ? 'stale' : t.status] : null;
  });
  readonly eta = computed(() => {
    const minutes = this.tracking()?.eta_minutes;
    if (!this.active() || minutes === null || minutes === undefined || !Number.isFinite(minutes) || minutes < 0) return null;
    return minutes === 0 ? this.copy().arriving : `${minutes} ${this.copy().minutes}`;
  });
  readonly phone = computed(() => {
    const p = (this.tracking()?.courier?.phone ?? '').replace(/[^\d+]/g, '');
    return /^\+?\d{5,15}$/.test(p) ? `tel:${p}` : null;
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => { clearTimeout(this.timer); this.request?.unsubscribe(); });
    effect(() => {
      const id = this.orderId();
      const startOpen = this.startOpen();
      untracked(() => { this.open.set(startOpen); this.load(id); });
    });
  }

  private load(id: number) {
    clearTimeout(this.timer);
    this.request?.unsubscribe();
    this.request = this.api.tracking(id).subscribe({
      next: t => { this.tracking.set(t); this.now.set(Date.now()); this.schedule(id); },
      error: () => this.schedule(id),                     // a network hiccup: try again later, keep what we showed
    });
  }

  private schedule(id: number) {
    const status = this.tracking()?.order_status;
    if (status === 'shipped' || status === 'paid' || status === 'pending') {
      this.timer = setTimeout(() => this.load(id), status === 'shipped' ? 15_000 : 30_000);
    }
  }
}
