"""Knowledge maintenance planning and execution behavior.

Keeping kept knowledge true is off until you register a check: until then
every entry is used as it was written. A check reads again what an entry
rests on and says still correct, wrong (a flag on that revision) or can't
tell. Example: flag entries whose valid-until date has passed. Call
register_knowledge_checks(app) where the app is built; every path that
shows kept knowledge to the model then runs the checks first. Flags are kept
for people in the notice store open_application_stores builds beside the
project's other stores. See
`uv run --no-sync cayu guide knowledge-upkeep`.
"""

# from cayu import CayuApp
# from cayu.knowledge.checks import valid_until_check
#
#
# def register_knowledge_checks(app: CayuApp) -> None:
#     app.knowledge_checks.register(valid_until_check())
