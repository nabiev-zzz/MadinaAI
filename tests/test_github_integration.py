import base64
import unittest
from unittest.mock import Mock, patch

from app.integrations.github import GitHubClient, GitHubError


class GitHubClientTests(unittest.TestCase):
    def response(self, status=200, payload=None):
        response = Mock()
        response.status_code = status
        response.content = b"{}"
        response.json.return_value = payload if payload is not None else {}
        return response

    def test_token_is_required(self):
        with patch.dict("os.environ", {"MADINA_GITHUB_TOKEN": ""}, clear=False):
            with self.assertRaises(GitHubError):
                GitHubClient()

    @patch("requests.Session.request")
    def test_lists_authenticated_repositories(self, request):
        request.return_value = self.response(payload=[{"full_name": "owner/demo", "private": True}])
        client = GitHubClient("secret-test-token")
        repos = client.list_repositories(limit=10)
        self.assertEqual(repos[0]["full_name"], "owner/demo")
        self.assertEqual(client.session.headers["Authorization"], "Bearer secret-test-token")
        request.assert_called_once()

    @patch("requests.Session.request")
    def test_reads_utf8_file_and_sha(self, request):
        encoded = base64.b64encode("print('salom')".encode()).decode()
        request.return_value = self.response(payload={
            "type": "file", "encoding": "base64", "content": encoded,
            "sha": "blob-sha", "path": "main.py",
        })
        result = GitHubClient("token").read_file("owner/repo", "main.py")
        self.assertEqual(result["content"], "print('salom')")
        self.assertEqual(result["sha"], "blob-sha")

    @patch("requests.Session.request")
    def test_update_file_encodes_content(self, request):
        request.return_value = self.response(payload={"commit": {"sha": "commit-sha"}})
        GitHubClient("token").update_file(
            "owner/repo", "main.py", "print('updated')", "blob-sha", "Update main.py"
        )
        payload = request.call_args.kwargs["json"]
        self.assertEqual(base64.b64decode(payload["content"]).decode(), "print('updated')")
        self.assertEqual(payload["sha"], "blob-sha")

    @patch("requests.Session.request")
    def test_auth_errors_do_not_expose_token(self, request):
        request.return_value = self.response(status=401, payload={"message": "bad token"})
        with self.assertRaisesRegex(GitHubError, "token noto'g'ri"):
            GitHubClient("never-print-this").get_repository("owner/repo")


if __name__ == "__main__":
    unittest.main()
