# -*- coding: utf-8 -*-
"""
Lateralus Standard Library - Observable (Reactive Extensions)
"""

class Observable:
    def __init__(self, subscribe_func):
        self._subscribe = subscribe_func

    def subscribe(self, observer):
        return self._subscribe(observer)

    def zip_with(self, *others):
        """
        Zips this observable with one or more other observables.
        Emits items combined via a tuple (or zip function if supplied, but standard zip yields tuples).
        """
        sources = [self] + list(others)
        
        def subscribe(observer):
            latest_values = [None] * len(sources)
            has_value = [False] * len(sources)
            completed = [False] * len(sources)
            subscriptions = [None] * len(sources)
            
            is_terminated = [False]
            
            def check_completion():
                if all(completed):
                    if not is_terminated[0]:
                        is_terminated[0] = True
                        observer.on_completed()

            def make_on_next(i):
                def on_next(val):
                    if is_terminated[0]:
                        return
                    latest_values[i] = val
                    has_value[i] = True
                    if all(has_value):
                        try:
                            res = tuple(latest_values)
                            observer.on_next(res)
                        except Exception as err:
                            if not is_terminated[0]:
                                is_terminated[0] = True
                                observer.on_error(err)
                return on_next

            def make_on_error(i):
                def on_error(err):
                    if not is_terminated[0]:
                        is_terminated[0] = True
                        for s in subscriptions:
                            if s and hasattr(s, 'dispose'):
                                s.dispose()
                        observer.on_error(err)
                return on_error

            def make_on_completed(i):
                def on_completed():