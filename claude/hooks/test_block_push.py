import json
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).with_name("block-push-from-main.sh")
HTTPS = ("git -c url.https://github.com/.insteadOf=git@github.com: -c credential.helper= "
         "-c credential.helper='!gh auth git-credential'")


def denied(command, cwd):
    payload = json.dumps({"tool_input": {"command": command}, "cwd": str(cwd)})
    out = subprocess.run(["bash", str(HOOK)], input=payload, capture_output=True, text=True, check=True).stdout
    return bool(out) and json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.fixture
def checkout(tmp_path):
    def make(branch):
        subprocess.run(["git", "init", "--quiet", f"--initial-branch={branch}", str(tmp_path)], check=True)
        (tmp_path / "sub").mkdir()
        return tmp_path
    return make


@pytest.mark.parametrize("command", [
    "git push origin main",
    f"{HTTPS} push origin main",
    f"{HTTPS} push origin HEAD:main",
    f"{HTTPS} push origin HEAD:refs/heads/main",
    f"{HTTPS} push origin +main --force",
    f"{HTTPS} push origin 'main'",
    'git -C /tmp -c "a.b=c d" push origin master',
    "git fetch && git push origin main && echo done",
    "git --no-pager push origin main",
    "/usr/bin/git push origin main",
    "(git push origin main)",
    "bash -c 'git push origin main'",
    "echo $(git push origin main)",
    "git push origin main>/dev/null",
    "git push 2>&1 origin main",
    "git push origin \\\n  main",
    "git push origin HEAD:heads/main",
    "git push origin :",
    "git push --all origin",
    "git push --mirror",
    "git push origin feature main",
    "b=main; git push origin $b",
    "git switch main && git push",
    "gh pr merge 1 && git push origin main",
    "git switch main && cd sub && git push",
    "for b in main feature; do git push origin $b; done",
    "git push origin 'refs/heads/*:refs/heads/*'",
    "git push --repo=origin main",
])
def test_naming_main_is_denied_on_any_branch(checkout, command):
    assert denied(command, checkout("feature"))


@pytest.mark.parametrize("command", ["git push", f"{HTTPS} push", f"{HTTPS} push origin HEAD"])
def test_any_push_is_denied_on_main(checkout, command):
    assert denied(command, checkout("main"))


@pytest.mark.parametrize("command", [
    "git push origin feature",
    f"{HTTPS} push origin feature",
    "git push origin fix/main-menu",
    "git push origin claude/main",
    "git push origin feature && gh pr create --base main",
    f"{HTTPS} fetch origin main",
    "git commit -m 'Block git push origin main' && git push",
    "gh pr create --body 'run git push to main'",
    "git push origin feature # not main",
    "git push origin main:feature",
    "git push --dry-run origin main",
    "git switch -c topic && git push",
    'git push -u origin "$(git branch --show-current)"',
    'B=$(git branch --show-current); git push -u origin "$B"',
    "git checkout main notes.txt && git push origin feature",
    "git switch --detach main && git push origin HEAD:topic",
    "git checkout main && git pull && git checkout - && git push",
    "cat <<'X' > note\ngit push origin main\nX",
])
def test_feature_branch_push_passes(checkout, command):
    assert not denied(command, checkout("feature"))


@pytest.mark.parametrize("command", ["git stash push", "git log main", f"{HTTPS} fetch origin main"])
def test_other_git_commands_pass_on_main(checkout, command):
    assert not denied(command, checkout("main"))


@pytest.mark.parametrize("options", ["", "-c a.b=c "])
def test_dash_c_directory_is_the_repo_checked(checkout, tmp_path_factory, options):
    repo = checkout("main")
    assert denied(f"git -C {repo} {options}push", tmp_path_factory.mktemp("elsewhere"))


def test_dash_c_directory_of_another_command_is_ignored(checkout, tmp_path_factory):
    main, elsewhere = checkout("main"), tmp_path_factory.mktemp("elsewhere")
    subprocess.run(["git", "init", "--quiet", "--initial-branch=feature", str(elsewhere)], check=True)
    assert denied(f"git -C {elsewhere} commit -m x && git push", main)
    assert not denied(f"git -C {main} fetch && git push origin feature", elsewhere)


@pytest.mark.parametrize("command", [
    "gh pr checkout 12 && git push",
    "git switch -c topic && cd sub && git push -u origin topic",
    "git checkout only-on-remote && git push",
])
def test_leaving_main_first_passes(checkout, command):
    repo = checkout("main")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "commit", "--quiet", "--allow-empty", "--message=x"], check=True)
    subprocess.run([*git, "update-ref", "refs/remotes/origin/only-on-remote", "HEAD"], check=True)
    assert not denied(command, repo)


def test_dash_returns_to_the_branch_git_remembers(checkout):
    repo = checkout("main")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "commit", "--quiet", "--allow-empty", "--message=x"], check=True)
    subprocess.run([*git, "switch", "--quiet", "-c", "feature"], check=True)
    assert denied("git checkout - && git push", repo)
