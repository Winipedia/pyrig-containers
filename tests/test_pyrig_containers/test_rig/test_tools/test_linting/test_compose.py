"""Test module."""

import re

from pyrig.rig.tools.packages.manager import PackageManager
from pyrig.rig.tools.security.secrets import SecretsChecker

from pyrig_containers.rig.tools.linting.compose import ComposeLinter


class TestComposeLinter:
    """Test class."""

    def test_check_args(self) -> None:
        """Test method."""
        assert ComposeLinter.I.check_args() == ("compose-lint", "check")

    def test_check_hook(self) -> None:
        """Test method."""
        hook = ComposeLinter.I.check_hook()
        assert hook["priority"] > SecretsChecker.I.check_hook()["priority"]
        assert hook["types"] == ["yaml"]
        assert hook["files"] == r"^compose[^/]*$"
        assert re.search(hook["files"], "compose.yml")
        assert re.search(hook["files"], "compose.yaml")
        assert re.search(hook["files"], "compose.production.yml")
        assert re.search(hook["files"], "compose-custom.yml")
        assert not re.search(hook["files"], "compose-modes/build.yml")
        assert not re.search(hook["files"], "compose-modes/pull.yml")
        assert not re.search(hook["files"], "deploy/compose.yml")
        assert not re.search(hook["files"], "compose.config/other.yml")
        assert not re.search(hook["files"], "docker-compose.yml")
        assert not re.search(hook["files"], "notcompose.yml")
        assert not re.search(hook["files"], "pyproject.toml")

    def test_group(self) -> None:
        """Test method."""
        assert ComposeLinter.I.group() == "code-quality"

    def test_image_url(self) -> None:
        """Test method."""
        assert ComposeLinter.I.image_url() == (
            "https://img.shields.io/badge/containers-compose--lint-blue"
        )

    def test_link_url(self) -> None:
        """Test method."""
        assert ComposeLinter.I.link_url() == "https://tmatens.github.io/compose-lint"

    def test_lint_compose(self) -> None:
        """Test method."""
        args = ComposeLinter.I.check_args()
        assert ComposeLinter.I.lint_compose() == PackageManager.I.run_args(*args)

    def test_name(self) -> None:
        """Test method."""
        assert ComposeLinter.I.name() == "compose-lint"
