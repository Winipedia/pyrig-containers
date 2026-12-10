"""Wrapper around the Hadolint container build file linter."""

from pathlib import Path
from typing import Any, override

from pyrig.core.subprocesses import Args
from pyrig.rig.tools.base.hooks import CheckHookTool
from pyrig.rig.tools.base.tool import Group
from pyrig.rig.tools.packages.manager import PackageManager
from pyrig.rig.tools.security.secrets import SecretsChecker
from pyrig.rig.tools.version_control.hooks.manager import VersionControlHookManager


class ContainerfileLinter(CheckHookTool):
    """Lint container build files with Hadolint."""

    @override
    def check_hook(self) -> dict[str, Any]:
        """Return the Containerfile lint hook."""
        return VersionControlHookManager.I.local_hook(
            self.lint_containerfile,
            priority=VersionControlHookManager.I.deprioritize(
                SecretsChecker.I.check_hook(),
            ),
            files=rf"^{self.file().as_posix()}$",
            args=Args("--failure-threshold=style"),
        )

    @override
    def dev_dependencies(self) -> tuple[str, ...]:
        """Return the package providing Hadolint."""
        return ("hadolint-py",)

    @override
    def group(self) -> str:
        """Return the code-quality badge group."""
        return Group.CODE_QUALITY

    @override
    def image_url(self) -> str:
        """Return the Hadolint badge URL."""
        return f"https://img.shields.io/badge/containers-{self.shield_name()}-blue"

    @override
    def link_url(self) -> str:
        """Return the Hadolint project URL."""
        return "https://github.com/hadolint/hadolint"

    @override
    def name(self) -> str:
        """Return the Hadolint executable name."""
        return "hadolint"

    @override
    def check_args(self, *args: str) -> Args:
        """Return Hadolint arguments."""
        return self.args(*args)

    def file(self) -> Path:
        """Return the path to the Containerfile."""
        from pyrig_containers.rig.configs.containers.file import ContainerfileConfigFile  # noqa: PLC0415

        return ContainerfileConfigFile.I.path()

    def lint_containerfile(self) -> Args:
        """Return the command used by the lint hook."""
        return PackageManager.I.run_args(*self.check_args())
