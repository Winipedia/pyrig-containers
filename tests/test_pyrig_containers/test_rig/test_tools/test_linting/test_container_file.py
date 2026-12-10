"""Test module."""

from pathlib import Path

from pyrig.rig.tools.packages.manager import PackageManager
from pyrig.rig.tools.security.secrets import SecretsChecker

from pyrig_containers.rig.tools.linting.container_file import ContainerfileLinter


class TestContainerfileLinter:
    """Test class."""

    def test_check_args(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.check_args() == ("hadolint",)

    def test_check_hook(self) -> None:
        """Test method."""
        hook = ContainerfileLinter.I.check_hook()
        assert hook["priority"] > SecretsChecker.I.check_hook()["priority"]
        assert hook["args"] == ["--failure-threshold=style"]
        assert hook["files"] == r"^Containerfile$"

    def test_dev_dependencies(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.dev_dependencies() == ("hadolint-py",)

    def test_file(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.file() == Path("Containerfile")

    def test_group(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.group() == "code-quality"

    def test_image_url(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.image_url() == (
            "https://img.shields.io/badge/containers-hadolint-blue"
        )

    def test_link_url(self) -> None:
        """Test method."""
        assert (
            ContainerfileLinter.I.link_url() == "https://github.com/hadolint/hadolint"
        )

    def test_lint_containerfile(self) -> None:
        """Test method."""
        args = ContainerfileLinter.I.check_args()
        assert ContainerfileLinter.I.lint_containerfile() == PackageManager.I.run_args(
            *args,
        )

    def test_name(self) -> None:
        """Test method."""
        assert ContainerfileLinter.I.name() == "hadolint"
