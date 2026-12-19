"""Durable event watcher construction and delivery policy.

Example: react when a person approves or denies a tool call. In app.py call
app.register_event_watcher(APPROVAL_OUTCOMES); `cayu serve` runs registered
watchers. The app's configured stores keep watcher cursors in its database,
so a restart does not deliver old events again. See
`uv run --no-sync cayu guide long-running`.
"""

# from cayu.events import EventType
# from cayu.observability import EventWatcher
# from cayu.sessions import EventQuery
#
#
# def record_approval_outcome(context):
#     event = context.record.event  # Delivered at least once: make this idempotent.
#     print(event.session_id, event.type.value, event.payload.get("reason"))
#
#
# APPROVAL_OUTCOMES = EventWatcher(
#     name="approval-outcomes",
#     query=EventQuery(
#         event_types=(EventType.TOOL_CALL_APPROVED, EventType.TOOL_CALL_APPROVAL_DENIED)
#     ),
#     handler=record_approval_outcome,
# )
