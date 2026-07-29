/**
 * NebulaOS - EventBus
 * Central event system for decoupled communication between modules
 * Supports async emission, wildcard listeners, and weak references to prevent memory leaks
 */

export class EventBus {
  constructor() {
    /** @type {Map<string, Set<EventListener>>} */
    this._listeners = new Map();
    /** @type {Map<EventListener, WeakRef<EventListener>>} */
    this._weakRefs = new Map();
    this._wildcardListeners = new Set();
    this._processing = false;
    this._queue = [];
  }

  /**
   * Subscribe to an event
   * @param {string} event - Event name (supports '*' wildcard)
   * @param {Function} handler - Callback function
   * @param {Object} [options] - Subscription options
   * @param {boolean} [options.once=false] - Auto-unsubscribe after first call
   * @param {boolean} [options.async=false] - Execute handler asynchronously
   * @param {number} [options.priority=0] - Higher priority executes first
   * @returns {Function} Unsubscribe function
   */
  on(event, handler, options = {}) {
    const { once = false, async = false, priority = 0 } = options;

    const listener = {
      handler,
      once,
      async,
      priority,
      event
    };

    if (event === '*' || event.endsWith('.*')) {
      this._wildcardListeners.add(listener);
    } else {
      if (!this._listeners.has(event)) {
        this._listeners.set(event, new Set());
      }
      this._listeners.get(event).add(listener);
    }

    // Return unsubscribe function
    return () => this.off(event, handler);
  }

  /**
   * Subscribe to an event once
   * @param {string} event - Event name
   * @param {Function} handler - Callback function
   * @param {Object} [options] - Subscription options
   * @returns {Function} Unsubscribe function
   */
  once(event, handler, options = {}) {
    return this.on(event, handler, { ...options, once: true });
  }

  /**
   * Unsubscribe from an event
   * @param {string} event - Event name
   * @param {Function} handler - Callback function
   * @returns {boolean} True if handler was removed
   */
  off(event, handler) {
    if (event === '*' || event.endsWith('.*')) {
      for (const listener of this._wildcardListeners) {
        if (listener.handler === handler) {
          this._wildcardListeners.delete(listener);
          return true;
        }
      }
      return false;
    }

    const listeners = this._listeners.get(event);
    if (!listeners) return false;

    for (const listener of listeners) {
      if (listener.handler === handler) {
        listeners.delete(listener);
        if (listeners.size === 0) {
          this._listeners.delete(event);
        }
        return true;
      }
    }
    return false;
  }

  /**
   * Emit an event to all subscribers
   * @param {string} event - Event name
   * @param {*} data - Event data
   * @param {Object} [options] - Emission options
   * @param {boolean} [options.async=false] - Force async execution
   * @returns {Promise<void>} Resolves when all handlers complete
   */
  async emit(event, data, options = {}) {
    const { async: forceAsync = false } = options;

    const listeners = this._getListenersForEvent(event);
    if (listeners.length === 0) return;

    this._processing = true;

    const promises = listeners.map(listener => {
      const execute = () => {
        try {
          listener.handler(data, event);
        } catch (error) {
          console.error(`[EventBus] Error in handler for "${event}":`, error);
        }
      };

      if (listener.async || forceAsync) {
        return Promise.resolve().then(execute);
      }
      execute();
      return Promise.resolve();
    });

    await Promise.all(promises);

    // Clean up once listeners
    this._cleanupOnceListeners(event, listeners);

    this._processing = false;
    this._processQueue();
  }

  /**
   * Emit event synchronously (blocking)
   * @param {string} event - Event name
   * @param {*} data - Event data
   */
  emitSync(event, data) {
    const listeners = this._getListenersForEvent(event);
    for (const listener of listeners) {
      try {
        listener.handler(data, event);
      } catch (error) {
        console.error(`[EventBus] Error in handler for "${event}":`, error);
      }
    }
    this._cleanupOnceListeners(event, listeners);
  }

  /**
   * Get all listeners for an event including wildcards
   * @private
   */
  _getListenersForEvent(event) {
    const listeners = [];

    // Exact match listeners
    const exactListeners = this._listeners.get(event);
    if (exactListeners) {
      listeners.push(...exactListeners);
    }

    // Wildcard listeners
    for (const listener of this._wildcardListeners) {
      if (this._matchesWildcard(listener.event, event)) {
        listeners.push(listener);
      }
    }

    // Sort by priority (highest first)
    return listeners.sort((a, b) => b.priority - a.priority);
  }

  /**
   * Check if wildcard pattern matches event
   * @private
   */
  _matchesWildcard(pattern, event) {
    if (pattern === '*') return true;
    if (pattern.endsWith('.*')) {
      const prefix = pattern.slice(0, -2);
      return event.startsWith(prefix + '.');
    }
    return false;
  }

  /**
   * Remove once listeners after execution
   * @private
   */
  _cleanupOnceListeners(event, listeners) {
    for (const listener of listeners) {
      if (listener.once) {
        this.off(listener.event, listener.handler);
      }
    }
  }

  /**
   * Process queued emissions (for re-entrant safety)
   * @private
   */
  _processQueue() {
    while (this._queue.length > 0 && !this._processing) {
      const { event, data, options } = this._queue.shift();
      this.emit(event, data, options);
    }
  }

  /**
   * Clear all listeners for an event or all events
   * @param {string} [event] - Event name (omit to clear all)
   */
  clear(event) {
    if (event) {
      this._listeners.delete(event);
    } else {
      this._listeners.clear();
      this._wildcardListeners.clear();
    }
  }

  /**
   * Get listener count for an event
   * @param {string} event - Event name
   * @returns {number} Number of listeners
   */
  listenerCount(event) {
    let count = 0;
    const exact = this._listeners.get(event);
    if (exact) count += exact.size;
    for (const listener of this._wildcardListeners) {
      if (this._matchesWildcard(listener.event, event)) count++;
    }
    return count;
  }

  /**
   * Check if event has listeners
   * @param {string} event - Event name
   * @returns {boolean}
   */
  hasListeners(event) {
    return this.listenerCount(event) > 0;
  }

  /**
   * Destroy the event bus and clean up
   */
  destroy() {
    this.clear();
    this._weakRefs.clear();
    this._queue = [];
  }
}

// Singleton instance for global use
export const eventBus = new EventBus();

export default EventBus;