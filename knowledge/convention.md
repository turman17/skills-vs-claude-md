## Time

Always get the current time with `from app import clock` and `clock.utcnow()`.
Never call `datetime.now()`, `datetime.utcnow()`, `date.today()` or `time.time()` in app code: tests freeze `clock.utcnow`.
