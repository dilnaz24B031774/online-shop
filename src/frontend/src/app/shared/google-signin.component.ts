import { AfterViewInit, Component, ElementRef, NgZone, OnDestroy, ViewChild, computed, inject, input, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Router } from '@angular/router';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { I18nService } from '../core/i18n.service';

/** The bits of Google Identity Services (accounts.google.com/gsi/client) this button uses. */
interface GoogleId {
  initialize(options: { client_id: string; callback: (r: { credential?: string }) => void;
                        ux_mode?: 'popup'; auto_select?: boolean; cancel_on_tap_outside?: boolean }): void;
  renderButton(element: HTMLElement, options: Record<string, string | number>): void;
}
declare global { interface Window { google?: { accounts: { id: GoogleId } } } }

let scriptLoading: Promise<void> | null = null;
function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve();
  scriptLoading ??= new Promise<void>((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.defer = true;
    script.onload = () => resolve();
    script.onerror = () => { scriptLoading = null; reject(new Error('gsi')); };
    document.head.appendChild(script);
  });
  return scriptLoading;
}

const COPY = {
  en: { or: 'or', failed: 'Google sign-in did not work. Please try again.', staff: 'Staff accounts sign in with their password.',
        disabled: 'This account is disabled.', offline: 'Google sign-in could not load. Check the connection.', welcome: 'Welcome to Sauda!' },
  ru: { or: 'или', failed: 'Не удалось войти через Google. Попробуйте ещё раз.', staff: 'Сотрудники входят по логину и паролю.',
        disabled: 'Этот аккаунт отключён.', offline: 'Не удалось загрузить вход через Google. Проверьте интернет.', welcome: 'Добро пожаловать в Sauda!' },
  kk: { or: 'немесе', failed: 'Google арқылы кіру мүмкін болмады. Қайталап көріңіз.', staff: 'Қызметкерлер логин мен құпиясөз арқылы кіреді.',
        disabled: 'Бұл аккаунт өшірілген.', offline: 'Google арқылы кіру жүктелмеді. Интернетті тексеріңіз.', welcome: 'Sauda-ға қош келдіңіз!' },
};

/**
 * "Sign in with Google" for the login and register pages. Shown only when the shop has a
 * GOOGLE_CLIENT_ID; the first sign-in creates a customer account.
 */
@Component({
  selector: 'app-google-signin',
  template: `
    @if (enabled()) {
      <div class="divider" aria-hidden="true"><span>{{ copy().or }}</span></div>
      <div class="google-slot" #slot [class.busy]="busy()"></div>
      @if (error()) { <p class="google-error" role="alert">{{ error() }}</p> }
    }
  `,
  styles: [`
    :host { display: block; }
    .divider { display: flex; align-items: center; gap: .8rem; margin: 1.1rem 0; color: var(--muted); font-size: .8rem; }
    .divider::before, .divider::after { content: ''; flex: 1; height: 1px; background: var(--line); }
    .google-slot { display: flex; justify-content: center; min-height: 44px; }
    .google-slot.busy { opacity: .5; pointer-events: none; }
    .google-error { margin: .6rem 0 0; color: var(--red); font-size: .82rem; text-align: center; }
  `],
})
export class GoogleSigninComponent implements AfterViewInit, OnDestroy {
  readonly returnUrl = input('/');
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly zone = inject(NgZone);
  private readonly i = inject(I18nService);
  readonly copy = computed(() => COPY[this.i.lang()]);
  readonly enabled = signal(false);
  readonly busy = signal(false);
  readonly error = signal('');
  @ViewChild('slot') private slot?: ElementRef<HTMLDivElement>;
  private clientId = '';
  private destroyed = false;

  ngAfterViewInit() {
    this.api.googleConfig().subscribe({
      next: ({ client_id }) => {
        if (!client_id || this.destroyed) return;
        this.clientId = client_id;
        this.enabled.set(true);
        setTimeout(() => this.render());           // wait for the slot to appear
      },
      error: () => {},                             // no Google: the normal form is enough
    });
  }

  ngOnDestroy() { this.destroyed = true; }

  private async render() {
    try {
      await loadGoogleScript();
    } catch {
      this.error.set(this.copy().offline);
      return;
    }
    const google = window.google?.accounts?.id;
    if (!google || !this.slot || this.destroyed) return;
    google.initialize({
      client_id: this.clientId, ux_mode: 'popup', auto_select: false, cancel_on_tap_outside: true,
      callback: response => this.zone.run(() => this.signIn(response.credential)),
    });
    const width = Math.min(400, Math.max(220, this.slot.nativeElement.clientWidth || 320));
    google.renderButton(this.slot.nativeElement, {
      type: 'standard', theme: 'outline', size: 'large', text: 'continue_with', shape: 'pill',
      logo_alignment: 'left', width, locale: this.i.lang() === 'kk' ? 'kk' : this.i.lang(),
    });
  }

  private signIn(credential?: string) {
    if (!credential) { this.error.set(this.copy().failed); return; }
    this.busy.set(true);
    this.error.set('');
    this.auth.loginWithGoogle(credential).subscribe({
      next: () => {
        this.busy.set(false);
        const target = this.returnUrl() || '/';
        const safe = target.startsWith('/') && !target.startsWith('//') && !target.includes('\\') ? target : '/';
        this.router.navigateByUrl(safe);
      },
      error: (e: HttpErrorResponse) => {
        this.busy.set(false);
        const code = e.error?.code;
        this.error.set(code === 'staff_password_only' ? this.copy().staff
          : code === 'account_disabled' ? this.copy().disabled : this.copy().failed);
      },
    });
  }
}
