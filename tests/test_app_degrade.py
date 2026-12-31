import app as appmod
from content import ContentStore
from conftest import write_section
from github import GitHubClient


def _client_with(data_dir):
    appmod.app.extensions["content_store"] = ContentStore(data_dir)
    appmod.app.extensions["github_client"] = GitHubClient(
        "nobody", transport=lambda url, headers: (_ for _ in ()).throw(RuntimeError("off"))
    )
    return appmod.app.test_client()


def test_corrupt_dsa_does_not_break_404_or_home(data_dir):
    write_section(data_dir, "dsa.json", "{corrupt")
    client = _client_with(data_dir)
    r404 = client.get("/no-such-page")
    assert r404.status_code == 404
    assert b"404" in r404.data
    assert client.get("/").status_code == 200


def test_missing_activity_still_renders_activity_page(data_dir):
    (data_dir / "activity.json").unlink()
    client = _client_with(data_dir)
    r = client.get("/activity")
    assert r.status_code == 200
    assert b"No activity recorded yet" in r.data
