import { Component, computed, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { AuthService } from '../core/auth.service';
import { CartService } from '../core/cart.service';
import { I18nService } from '../core/i18n.service';

const LABELS = {
  en: { home: 'Home', bonus: 'Bonuses' },
  ru: { home: 'Главная', bonus: 'Бонусы' },
  kk: { home: 'Басты', bonus: 'Бонустар' },
};

/** Phone-only tab bar at the bottom of the screen: the main places are always one thumb away. */
@Component({
  selector: 'app-bottom-nav',
  imports: [RouterLink, RouterLinkActive],
  template: `
    <nav class="tabs" [attr.aria-label]="i.lang() === 'ru' ? 'Основное меню' : i.lang() === 'kk' ? 'Негізгі мәзір' : 'Main menu'">
      <a routerLink="/" routerLinkActive="on" [routerLinkActiveOptions]="{ exact: true }">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>
        <span>{{ labels().home }}</span>
      </a>
      <a routerLink="/catalog" routerLinkActive="on">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
        <span>{{ i.t('nav.catalog') }}</span>
      </a>
      <a routerLink="/bonus" routerLinkActive="on" class="bonus">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="8" width="18" height="13" rx="1.5"/><path d="M12 8v13M3 12h18M12 8S9.5 3 7 4.5 9 8 12 8Zm0 0s2.5-5 5-3.5S15 8 12 8Z"/></svg>
        <span>{{ labels().bonus }}</span>
      </a>
      <a routerLink="/cart" routerLinkActive="on">
        <span class="icon">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2"/><circle cx="10" cy="20" r="1.4"/><circle cx="17" cy="20" r="1.4"/></svg>
          @if (cart.count() > 0) { <b class="badge" aria-hidden="true">{{ cart.count() > 99 ? '99+' : cart.count() }}</b> }
        </span>
        <span>{{ i.t('nav.cart') }}@if (cart.count() > 0) { <span class="sr-only"> ({{ cart.count() }})</span> }</span>
      </a>
      @if (auth.isLoggedIn()) {
        <a routerLink="/profile" routerLinkActive="on">
          <span class="avatar" aria-hidden="true">{{ initial() }}</span>
          <span>{{ i.t('nav.profile') }}</span>
        </a>
      } @else {
        <a routerLink="/login" routerLinkActive="on">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/></svg>
          <span>{{ i.t('nav.login') }}</span>
        </a>
      }
    </nav>
  `,
  styles: [`
    :host { display: none; }
    @media (max-width: 720px) {
      :host { display: block; position: fixed; left: 0; right: 0; bottom: 0; z-index: 60; }
      .tabs { display: grid; grid-template-columns: repeat(5, 1fr); background: color-mix(in srgb, var(--surface) 94%, transparent);
        backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border-top: 1px solid var(--line);
        padding: 6px 4px calc(6px + env(safe-area-inset-bottom)); box-shadow: 0 -6px 20px -14px rgba(14, 59, 46, .5); }
      a { display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 4px 2px; border-radius: 12px;
        color: var(--muted); font-size: .66rem; font-weight: 600; text-decoration: none !important; -webkit-tap-highlight-color: transparent; }
      a.on { color: var(--green-700); }
      a.on svg, a.on .avatar { transform: translateY(-1px); }
      svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; transition: transform .15s; }
      a.on svg { stroke-width: 2.2; }
      .bonus svg { color: #c9a227; }
      .icon { position: relative; display: block; }
      .badge { position: absolute; top: -5px; right: -9px; min-width: 17px; height: 17px; padding: 0 4px; border-radius: 9px;
        background: var(--amber); color: var(--green-900); font-size: .62rem; line-height: 17px; text-align: center; }
      .avatar { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-size: .7rem;
        background: var(--green-50); color: var(--green-700); border: 1.5px solid currentColor; }
      a.on .avatar { background: var(--green-700); color: #fff; border-color: var(--green-700); }
      .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
    }
  `],
})
export class BottomNavComponent {
  readonly i = inject(I18nService);
  readonly auth = inject(AuthService);
  readonly cart = inject(CartService);
  readonly labels = computed(() => LABELS[this.i.lang()]);
  readonly initial = computed(() => {
    const u = this.auth.user();
    return (u?.first_name || u?.username || '?').charAt(0).toUpperCase();
  });
}
