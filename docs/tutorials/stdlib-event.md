# Tutorial: Event-Driven Programming with `stdlib.event`

The Lateralus standard library provides a robust eventing system via `stdlib.event`. This tutorial covers how to set up event emitters, register both **one-shot** (`once`) and **persistent** (`on`) listeners, and manage event lifecycles in your applications.

---

## 1. Overview of Event Listeners

In Lateralus, events are dispatched through an `EventBus` or emitter. Listeners fall into two primary categories:

1. **Persistent Listeners (`on`)**: Fire every time the matching event is emitted. They remain active until explicitly unsubscribed.
2. **One-Shot Listeners (`once`)**: Fire exactly *once* upon the next occurrence of the event, and then automatically unregister themselves.

---

## 2. Basic Setup and Persistent Listeners (`on`)

Persistent listeners are ideal for continuous background tasks, logging, UI rendering updates, or state synchronization.

```lateralus
use stdlib.event::{EventBus, Event}

fn main() {
    let bus = EventBus.new()

    -- Register a persistent listener using 'on'
    let sub = bus.on("user:login", fn(event) {
        let username = event.data.username
        print("User logged in: {username}")
    })

    -- Emitting events multiple times triggers the persistent listener
    bus.emit("user:login", { username: "alice" })
    bus.emit("user:login", { username: "bob" })

    -- Output:
    -- User logged in: alice
    -- User logged in: bob

    -- Clean up subscription when no longer needed
    sub.unsubscribe()
}
```

---

## 3. One-Shot Listeners (`once`)

One-shot listeners are useful for initialization routines, timeout triggers, single-use authentication challenges, or waiting for a specific startup signal.

```lateralus
use stdlib.event::{EventBus}

fn main() {
    let bus = EventBus.new()

    -- Register a one-shot listener using 'once'
    bus.once("app:ready", fn(event) {
        print("Application is fully initialized. Running setup tasks...")
    })

    -- First emission triggers the listener and automatically removes it
    bus.emit("app:ready", {})

    -- Subsequent emissions will have no effect on this listener
    bus.emit("app:ready", {})

    -- Output:
    -- Application is fully initialized. Running setup tasks...
    -- (Nothing printed on second emit)
}
```

---

## 4. Practical Example: Combining `on` and `once`

Here is a complete, idiomatic Lateralus module demonstrating both listener types working together in a server lifecycle workflow:

```lateralus
use stdlib.event::{EventBus}
use stdlib.log

fn main() {
    let bus = EventBus.new()

    -- Persistent logger for all incoming requests
    bus.on("request:incoming", fn(ev) {
        log.info("Incoming request to {ev.data.path}")
    })

    -- One-shot listener for the very first health check
    bus.once("server:started", fn(ev) {
        print("Server startup sequence completed successfully on port {ev.data.port}.")
    })

    -- Simulate application startup and traffic flow
    bus.emit("server:started", { port: 8080 })
    
    bus.emit("request:incoming", { path: "/api/v1/status" })
    bus.emit("request:incoming", { path: "/api/v1/health" })

    -- Because 'server:started' was registered with 'once', emitting it again does nothing
    bus.emit("server:started", { port: 8080 })
}
```

---

## 5. Error Handling and Pipelines in Event Handlers

Event handlers in Lateralus support pipeline operators (`|>`) and error recovery blocks (`try/recover`) for robust event processing:

```lateralus
use stdlib.event::{EventBus}

fn main() {
    let bus = EventBus.new()

    bus.on("data:raw", fn(ev) {
        let result = try {
            ev.data.payload
                |> parse_json
                |> process_payload
        } recover err {
            print("Failed to process event payload: {err}")
            return Error(err)
        }
        
        print("Successfully processed payload: {result}")
    })
}
```

---

## Summary

- Use `bus.on(event_name, callback)` for continuous, persistent event listening.
- Use `bus.once(event_name, callback)` when you only care about the next single occurrence of an event.
- Always manage subscriptions using `.unsubscribe()` when persistent listeners are no longer needed to prevent memory leaks.