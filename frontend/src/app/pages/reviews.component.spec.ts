import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { provideRouter } from '@angular/router';
import { NEVER, of, Subject } from 'rxjs';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { CartService } from '../core/cart.service';
import { DeliveryService } from '../core/delivery.service';
import { FavoritesService } from '../core/favorites.service';
import { ImagesService } from '../core/images.service';
import { Order, ProductDetail, Review, User } from '../core/models';
import { PayLinkService } from '../core/pay-link.service';
import { RegionService } from '../core/region.service';
import { OrdersComponent } from './orders.component';
import { ProductComponent } from './product.component';

const CUSTOMER: User = {
  id: 7, username: 'customer', email: 'customer@example.com', first_name: '', last_name: '',
  phone: '', role: 'customer', preferred_language: 'en', preferred_currency: 'USD',
};
const PRODUCT: ProductDetail = {
  id: 3, sku: 'TEST-MOUSE', name_en: 'Mouse', name_ru: 'Мышь', name_kk: 'Тінтуір',
  description_en: '', description_ru: '', description_kk: '', price: '10.00',
  stock_quantity: 5, brand: '', image_url: '', avg_rating: null, review_count: 0,
  category: { id: 1, name_en: 'Electronics', name_ru: 'Электроника', name_kk: 'Электроника' },
  reviews: [], review_eligibility: {
    can_review: true, remaining_purchases: 2, reason: null,
    purchases: [
      { order_item_id: 11, order_id: 21, purchased_at: '2026-11-20T10:00:00Z' },
      { order_item_id: 12, order_id: 22, purchased_at: '2026-11-21T10:00:00Z' },
    ],
  },
};

describe('Reviews from received orders', () => {
  let api: jasmine.SpyObj<ApiService>;
  let fixture: ComponentFixture<OrdersComponent>;

  beforeEach(() => {
    localStorage.clear();
    api = jasmine.createSpyObj<ApiService>('ApiService', ['orders']);
    TestBed.configureTestingModule({ providers: [
      provideRouter([]), { provide: ApiService, useValue: api },
      { provide: PayLinkService, useValue: { ensure: () => {}, link: () => '' } },
      { provide: DeliveryService, useValue: { tracking: () => NEVER } },   // the live map is not part of these tests
    ] });
  });
  afterEach(() => { fixture?.destroy(); localStorage.clear(); });

  function render(status: Order['status'], paymentStatus = 'paid', reviewId: number | null = null) {
    api.orders.and.returnValue(of([{
      id: 22, status, payment_status: paymentStatus, payment_method: 'card',
      shipping_address: 'Almaty', total_amount: '10.00', discount_amount: '0.00', promo: null,
      created_at: '2026-11-21T10:00:00Z',
      items: [{ id: 12, product: PRODUCT, quantity: 1, unit_price: '10.00', line_total: '10.00', can_review: reviewId === null, review_id: reviewId }],
    }]));
    fixture = TestBed.createComponent(OrdersComponent);
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('links a received and paid order item to its own review form', () => {
    const link = render('delivered').querySelector<HTMLAnchorElement>('.review-link');
    expect(link?.getAttribute('href')).toBe('/product/3?order_item=12#reviews');
    expect(link?.textContent).toContain('Leave a review');
  });

  for (const status of ['pending', 'paid', 'shipped', 'cancelled'] as const) {
    it(`does not offer a review while the order is ${status}`, () => {
      expect(render(status).querySelector('.review-link')).toBeNull();
    });
  }

  it('does not offer a review for a delivered but unpaid order', () => {
    expect(render('delivered', 'pending').querySelector('.review-link')).toBeNull();
  });

  it('shows the published state instead of inviting a duplicate review', () => {
    const element = render('delivered', 'paid', 42);
    expect(element.querySelector('.review-link')).toBeNull();
    expect(element.querySelector('.reviewed')?.textContent).toContain('Review published');
  });
});

describe('Product review purchase selection', () => {
  let api: jasmine.SpyObj<ApiService>;
  let fixture: ComponentFixture<ProductComponent>;

  beforeEach(() => {
    localStorage.clear();
    api = jasmine.createSpyObj<ApiService>('ApiService', ['product', 'addReview', 'similarProducts']);
    api.product.and.returnValue(of(PRODUCT));
    api.similarProducts.and.returnValue(of([]));
    TestBed.configureTestingModule({ providers: [
      provideRouter([]), { provide: ApiService, useValue: api },
      { provide: AuthService, useValue: { user: signal(CUSTOMER), isLoggedIn: () => true } },
      { provide: CartService, useValue: { quantityOf: () => 0 } },
      { provide: RegionService, useValue: { current: signal(null) } },
      { provide: FavoritesService, useValue: { isLiked: () => false } },
      { provide: ImagesService, useValue: { src: () => null } },
    ] });
  });
  afterEach(() => { fixture?.destroy(); localStorage.clear(); });

  function render(orderItem = '12') {
    fixture = TestBed.createComponent(ProductComponent);
    fixture.componentRef.setInput('id', '3');
    fixture.componentRef.setInput('order_item', orderItem);
    fixture.detectChanges();
    return fixture.componentInstance;
  }

  it('preselects the purchase requested by the order link', () => {
    const component = render();
    expect(component.selectedPurchase()).toBe(12);
    expect((fixture.nativeElement as HTMLElement).querySelector('#reviews')).not.toBeNull();
    expect(component.canReview()).toBeTrue();
  });

  it('uses an eligible purchase when a link contains another customer’s order item', () => {
    expect(render('999').selectedPurchase()).toBe(11);
  });

  it('selects another eligible purchase when the query parameter changes on the same page', () => {
    const component = render();
    fixture.componentRef.setInput('order_item', '11');
    fixture.detectChanges();
    expect(component.selectedPurchase()).toBe(11);
    component.choosePurchase(999);
    expect(component.selectedPurchase()).toBe(11);
  });

  it('submits the selected purchase once and removes it after publication', () => {
    const submitted = new Subject<Review>();
    api.addReview.and.returnValue(submitted);
    const component = render();
    component.comment = 'Received the mouse, works well.';
    component.sendReview(3);
    component.sendReview(3);
    expect(api.addReview).toHaveBeenCalledOnceWith(3, 5, component.comment, [], 12);
    const remaining = PRODUCT.review_eligibility.purchases.slice(0, 1);
    api.product.and.returnValue(of({ ...PRODUCT, review_eligibility: { can_review: true, remaining_purchases: 1, reason: null, purchases: remaining } }));
    submitted.next({ id: 42, user_id: 7, username: 'customer', rating: 5, comment: component.comment, created_at: '2026-11-27T10:00:00Z' });
    submitted.complete();
    fixture.detectChanges();
    expect(component.reviewOk()).toBeTrue();
    expect(component.selectedPurchase()).toBe(11);
    expect(component.reviewBusy()).toBeFalse();
  });

  it('keeps the form unavailable until delivery and payment are confirmed', () => {
    api.product.and.returnValue(of({ ...PRODUCT, review_eligibility: { can_review: false, remaining_purchases: 0, reason: 'purchase_required', purchases: [] } }));
    const component = render();
    component.sendReview(3);
    expect(component.canReview()).toBeFalse();
    expect(api.addReview).not.toHaveBeenCalled();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('form.write')).toBeNull();
    expect(element.textContent).toContain('after receiving it');
  });
});
