"""Authenticated GitHub repository access for MADINA AI.

Credentials are read only from MADINA_GITHUB_TOKEN in the local .env file.
Never log tokens or raw authenticated response headers.
"""
from __future__ import annotations

import base64
import os
from typing import Any
from urllib.parse import quote

import requests


API = "https://api.github.com"
TIMEOUT = 20


class GitHubError(RuntimeError):
    """Safe, user-facing GitHub API error."""


class GitHubClient:
    def __init__(self, token: str | None = None) -> None:
        self.token = (token if token is not None else os.getenv("MADINA_GITHUB_TOKEN", "")).strip()
        if not self.token:
            raise GitHubError(
                "GitHub ulanishi sozlanmagan. .env fayliga MADINA_GITHUB_TOKEN kiriting."
            )
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "MADINA-AI",
        })

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self.session.request(
                method, f"{API}{path}", timeout=TIMEOUT, **kwargs
            )
        except requests.RequestException:
            raise GitHubError("GitHub bilan aloqa o'rnatilmadi. Internetni tekshir.") from None
        if response.status_code >= 400:
            messages = {
                401: "GitHub token noto'g'ri yoki muddati tugagan.",
                403: "GitHub ruxsati yetarli emas yoki API limitiga yetildi.",
                404: "Repozitoriy yoki fayl topilmadi, yoki token unga ruxsat olmagan.",
                409: "GitHub o'zgarishni qabul qilmadi: branch holatini tekshirish kerak.",
                422: "GitHub so'rovni rad etdi. Nom yoki parametrlarni tekshir.",
            }
            raise GitHubError(messages.get(response.status_code, f"GitHub xatosi: HTTP {response.status_code}."))
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            raise GitHubError("GitHub javobi o'qilmadi.") from None

    @staticmethod
    def _repo_path(repository: str) -> str:
        parts = repository.strip().split("/")
        if len(parts) != 2 or not all(parts):
            raise GitHubError("Repozitoriy nomi owner/repository ko'rinishida bo'lishi kerak.")
        return "/repos/" + "/".join(quote(part, safe="-_.") for part in parts)

    def list_repositories(self, limit: int = 100) -> list[dict[str, Any]]:
        repos: list[dict[str, Any]] = []
        page = 1
        while len(repos) < limit:
            batch = self._request(
                "GET", "/user/repos",
                params={"per_page": min(100, limit - len(repos)), "page": page, "sort": "updated", "direction": "desc"},
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < min(100, limit - (len(repos) - len(batch))):
                break
            page += 1
        return repos[:limit]

    def get_repository(self, repository: str) -> dict[str, Any]:
        return self._request("GET", self._repo_path(repository))

    def get_tree(self, repository: str, branch: str | None = None) -> list[dict[str, Any]]:
        repo = self.get_repository(repository)
        ref = quote(branch or repo.get("default_branch", "main"), safe="-._/")
        data = self._request("GET", f"{self._repo_path(repository)}/git/trees/{ref}", params={"recursive": "1"})
        if data.get("truncated"):
            raise GitHubError("Repozitoriy juda katta; fayllar ro'yxati qisqartirildi.")
        return data.get("tree", [])

    def read_file(self, repository: str, path: str, branch: str | None = None) -> dict[str, str]:
        clean = path.strip().strip("/")
        if not clean or ".." in clean.split("/"):
            raise GitHubError("Fayl yo'li noto'g'ri.")
        params = {"ref": branch} if branch else None
        data = self._request(
            "GET", f"{self._repo_path(repository)}/contents/{quote(clean, safe='/')}",
            params=params,
        )
        if data.get("type") != "file":
            raise GitHubError("Ko'rsatilgan manzil oddiy fayl emas.")
        if data.get("encoding") != "base64":
            raise GitHubError("Bu fayl matn sifatida o'qilmaydi.")
        try:
            raw = base64.b64decode(data["content"])
            content = raw.decode("utf-8")
        except (KeyError, ValueError, UnicodeDecodeError):
            raise GitHubError("Fayl UTF-8 matn emas yoki juda katta.") from None
        if len(content) > 80000:
            raise GitHubError("Fayl 80 KB dan katta. Hozircha xavfsiz tahrirlash uchun juda katta.")
        return {"content": content, "sha": data["sha"], "path": data["path"]}

    def update_file(self, repository: str, path: str, content: str, sha: str, message: str, branch: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "sha": sha,
        }
        if branch:
            payload["branch"] = branch
        return self._request("PUT", f"{self._repo_path(repository)}/contents/{quote(path, safe='/')}", json=payload)

    def create_file(self, repository: str, path: str, content: str, message: str, branch: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        }
        if branch:
            payload["branch"] = branch
        return self._request("PUT", f"{self._repo_path(repository)}/contents/{quote(path, safe='/')}", json=payload)

    def delete_file(self, repository: str, path: str, sha: str, message: str, branch: str | None = None) -> Any:
        payload: dict[str, Any] = {"message": message, "sha": sha}
        if branch:
            payload["branch"] = branch
        return self._request("DELETE", f"{self._repo_path(repository)}/contents/{quote(path, safe='/')}", json=payload)

    def create_branch(self, repository: str, branch: str, from_branch: str | None = None) -> dict[str, Any]:
        repo = self.get_repository(repository)
        base = from_branch or repo.get("default_branch", "main")
        ref = self._request("GET", f"{self._repo_path(repository)}/git/ref/heads/{quote(base, safe='-._/')}")
        return self._request(
            "POST", f"{self._repo_path(repository)}/git/refs",
            json={"ref": f"refs/heads/{branch}", "sha": ref["object"]["sha"]},
        )

    def create_pull_request(self, repository: str, title: str, head: str, base: str, body: str = "") -> dict[str, Any]:
        return self._request(
            "POST", f"{self._repo_path(repository)}/pulls",
            json={"title": title, "head": head, "base": base, "body": body},
        )
