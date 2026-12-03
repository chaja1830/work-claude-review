import json
import unittest
from unittest.mock import Mock, patch

from scripts import claude_review as bridge


def sample_issue(title="[claude-demo] Migration check", body="Review the rollback plan."):
    return {"number": 1, "title": title, "body": body, "state": "open"}


def issue_event(issue=None, sender="example-owner"):
    return {
        "action": "opened",
        "sender": {"login": sender},
        "repository": {"owner": {"login": "example-owner"}},
        "issue": issue or sample_issue(),
    }


class RequestRoutingTests(unittest.TestCase):
    def test_owner_can_request_review_and_outsider_cannot(self):
        github = Mock()
        self.assertEqual(bridge.requested_issue("issues", issue_event(), "", github), sample_issue())
        self.assertIsNone(
            bridge.requested_issue("issues", issue_event(sender="outsider"), "", github),
        )
        github.assert_not_called()

    def test_an_explicitly_allowed_connector_can_request_review(self):
        event = issue_event(sender="connector[bot]")
        self.assertEqual(
            bridge.requested_issue("issues", event, " Connector[bot] ", Mock()), sample_issue(),
        )

    def test_regular_issue_and_pull_request_do_not_trigger_review(self):
        event = issue_event(sample_issue("A regular issue"))
        self.assertIsNone(bridge.requested_issue("issues", event, "", Mock()))
        event["issue"] = dict(sample_issue(), pull_request={})
        self.assertIsNone(bridge.requested_issue("issues", event, "", Mock()))

    def test_manual_dispatch_reads_the_issue_from_github(self):
        github = Mock(return_value=sample_issue())
        event = dict(issue_event(), inputs={"issue_number": "1"})
        self.assertEqual(bridge.requested_issue("workflow_dispatch", event, "", github), sample_issue())
        github.assert_called_once_with("GET", "/issues/1")
        event["inputs"]["issue_number"] = "1.5"
        with self.assertRaises(bridge.BridgeError):
            bridge.requested_issue("workflow_dispatch", event, "", Mock())


class WorkflowTests(unittest.TestCase):
    def test_demo_claims_and_updates_one_comment_without_api_key(self):
        github = Mock(side_effect=[[], {"id": 42}, {}])
        with patch.object(bridge, "claude_review") as provider:
            bridge.review_issue(github, sample_issue(), None, None)
        provider.assert_not_called()
        self.assertEqual(github.call_args_list[1].args[:2], ("POST", "/issues/1/comments"))
        method, path, payload = github.call_args_list[2].args
        self.assertEqual((method, path), ("PATCH", "/issues/comments/42"))
        self.assertIn("Fixture only", payload["body"])

    def test_live_path_sends_one_bounded_api_request_and_posts_response(self):
        transport = Mock(side_effect=[
            [],
            {"id": 42},
            {"content": [{"type": "text", "text": "Test reply @example-owner"}]},
            {},
        ])
        with patch.object(bridge, "json_request", transport):
            github = bridge.github_client("sample/project", "github-test-key")
            issue = sample_issue("[claude-review] Check design", "Sample design")
            bridge.review_issue(github, issue, "claude-test-key", "test-model")
        self.assertEqual(transport.call_count, 4)
        request = transport.call_args_list[2]
        method, url, headers, payload = request.args
        self.assertEqual((method, url), ("POST", "https://api.anthropic.com/v1/messages"))
        self.assertEqual(headers["Authorization"], "Bearer claude-test-key")
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["max_tokens"], bridge.MAX_OUTPUT_TOKENS)
        self.assertEqual(json.loads(payload["messages"][0]["content"])["body"], "Sample design")
        response = transport.call_args_list[3].args[3]["body"]
        self.assertIn("Test reply @\u200bexample-owner", response)
        self.assertNotIn("test-key", response)

    def test_replay_with_a_claim_makes_no_second_api_call(self):
        github = Mock(return_value=[{
            "body": bridge.COMMENT_MARKER + "\nReview started.",
            "user": {"login": bridge.BOT_LOGIN},
        }])
        issue = sample_issue("[claude-review] Check design")
        with patch.object(bridge, "claude_review") as provider:
            bridge.review_issue(github, issue, "test-key", None)
        github.assert_called_once()
        provider.assert_not_called()

    def test_outsider_comment_cannot_claim_the_review(self):
        github = Mock(return_value=[{
            "body": bridge.COMMENT_MARKER,
            "user": {"login": "outsider"},
        }])
        self.assertFalse(bridge.has_response(github, "/issues/1"))

    def test_missing_key_updates_the_claim_and_reports_the_error(self):
        github = Mock(side_effect=[[], {"id": 42}, {}])
        issue = sample_issue("[claude-review] Check design")
        with self.assertRaisesRegex(bridge.BridgeError, "ANTHROPIC_API_KEY"):
            bridge.review_issue(github, issue, None, None)
        last = github.call_args.args
        self.assertEqual(last[:2], ("PATCH", "/issues/comments/42"))
        self.assertIn("Review failed", last[2]["body"])

    def test_limit_uses_utf8_bytes_and_runs_before_any_external_call(self):
        github = Mock()
        issue = sample_issue(body="한" * (bridge.MAX_REQUEST_BYTES // 3 + 1))
        with self.assertRaisesRegex(bridge.BridgeError, "UTF-8 bytes"):
            bridge.review_issue(github, issue, None, None)
        github.assert_not_called()


if __name__ == "__main__":
    unittest.main()
