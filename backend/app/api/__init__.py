"""FastAPI routers for FinAlly.

Thin HTTP layers over ``app.services``. Routers do request/response shaping and
delegate all business logic to the service functions. Shared runtime state
(``PriceCache``, market source) is reached via ``request.app.state.app_state``.
"""
