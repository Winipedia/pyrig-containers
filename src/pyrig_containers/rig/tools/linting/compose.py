"""Wrapper around the Docker Compose security linter."""

from typing import Any, override

from pyrig.core.subprocesses import Args
from pyrig.rig.tools.base.hooks import CheckHookTool
from pyrig.rig.tools.base.tool import Group
from pyrig.rig.tools.packages.manager import PackageManager
from pyrig.rig.tools.security.secrets import SecretsChecker
from pyrig.rig.tools.version_control.hooks.manager import VersionControlHookManager


class ComposeLinter(CheckHookTool):
    """Lint Docker Compose files with compose-lint."""

    @override
    def check_hook(self) -> dict[str, Any]:
        """Return the Compose lint hook."""
        return VersionControlHookManager.I.local_hook(
            self.lint_compose,
            args=Args("--fail-on=low"),
            priority=VersionControlHookManager.I.deprioritize(
                SecretsChecker.I.check_hook(),
            ),
            types=("yaml",),
            files=r"^compose[^/]*$",
        )

    @override
    def group(self) -> str:
        """Return the code-quality badge group."""
        return Group.CODE_QUALITY

    @override
    def image_url(self) -> str:
        """Return the compose-lint badge URL."""
        return f"https://img.shields.io/badge/containers-{self.shield_name()}-blue"

    @override
    def link_url(self) -> str:
        """Return the compose-lint documentation URL."""
        return "https://tmatens.github.io/compose-lint"

    @override
    def name(self) -> str:
        """Return the compose-lint executable name."""
        return "compose-lint"

    @override
    def check_args(self, *args: str) -> Args:
        """Return arguments for the compose-lint check subcommand."""
        return self.args("check", *args)

    def lint_compose(self) -> Args:
        """Return the compose-lint check command used by the lint hook."""
        return PackageManager.I.run_args(*self.check_args())
