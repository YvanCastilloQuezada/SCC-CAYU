from __future__ import annotations

import unittest

from opc_agents.opportunity_digest import opportunity_request_digest


class OpportunityDigestTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "idea": "Evaluate a new service",
            "context": {"sector": "software", "region": "PE"},
            "authorization_ref": "not-part-of-digest",
            "dispatch_intent_ref": "not-part-of-digest",
        }

    def test_digest_is_stable_for_mapping_and_nested_key_order(self):
        reordered = dict(self.request)
        reordered["context"] = {"region": "PE", "sector": "software"}
        self.assertEqual(
            opportunity_request_digest(self.request),
            opportunity_request_digest(reordered),
        )

    def test_none_context_is_canonicalized_as_empty_object(self):
        without_context = dict(self.request)
        without_context.pop("context")
        explicit_empty_context = dict(self.request, context={})
        self.assertEqual(
            opportunity_request_digest(without_context),
            opportunity_request_digest(explicit_empty_context),
        )

    def test_authorization_metadata_is_not_part_of_request_digest(self):
        changed_metadata = dict(self.request)
        changed_metadata["authorization_ref"] = "different-auth"
        changed_metadata["dispatch_intent_ref"] = "different-intent"
        self.assertEqual(
            opportunity_request_digest(self.request),
            opportunity_request_digest(changed_metadata),
        )

    def test_non_json_context_is_rejected(self):
        invalid = dict(self.request, context={"unsupported": object()})
        with self.assertRaises((TypeError, ValueError)):
            opportunity_request_digest(invalid)

    def test_non_object_context_is_rejected(self):
        invalid = dict(self.request, context=["not", "an", "object"])
        with self.assertRaises(ValueError):
            opportunity_request_digest(invalid)

    def test_missing_authorized_scope_field_is_rejected(self):
        invalid = dict(self.request)
        invalid.pop("scc_task_id")
        with self.assertRaises(ValueError):
            opportunity_request_digest(invalid)


if __name__ == "__main__":
    unittest.main()
