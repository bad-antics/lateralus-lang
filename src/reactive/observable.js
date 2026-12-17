// src/reactive/observable.js

export class Subscription {
  constructor(unsubscribeFn) {
    this._unsubscribeFn = unsubscribeFn;
    this._closed = false;
  }

  unsubscribe() {
    if (!this._closed) {
      this._closed = true;
      if (typeof this._unsubscribeFn === 'function') {
        this._unsubscribeFn();
      }
      this._unsubscribeFn = null;
    }
  }

  get closed() {
    return this._closed;
  }
}

export class Observable {
  constructor(subscribe) {
    this._subscribe = subscribe;
  }

  subscribe(observer) {
    let sink = observer;
    if (typeof observer === 'function') {
      sink = { next: observer };
    }

    const subscription = this._subscribe(sink);
    if (subscription instanceof Subscription) {
      return subscription;
    } else if (typeof subscription === 'function') {
      return new Subscription(subscription);
    }
    return new Subscription(() => {});
  }

  static from_signal(signal, eventName = 'change') {
    return new Observable((observer) => {
      const handler = (event) => {
        if (observer.next) {
          observer.next(event);
        }
      };

      if (signal && typeof signal.addEventListener === 'function') {
        signal.addEventListener(eventName, handler);
      } else if (signal && typeof signal.on === 'function') {
        signal.on(eventName, handler);
      }

      let isUnsubscribed = false;
      return new Subscription(() => {
        if (isUnsubscribed) return;
        isUnsubscribed = true;

        if (signal && typeof signal.removeEventListener === 'function') {
          signal.removeEventListener(eventName, handler);
        } else if (signal && typeof signal.off === 'function') {
          signal.off(eventName, handler);
        }
      });
    });
  }
}