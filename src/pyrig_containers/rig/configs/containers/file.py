"""Containerfile configuration management."""

import json
from collections import defaultdict
from pathlib import Path
from typing import override

from pyrig.core.subprocesses import Args
from pyrig.rig.configs.base.string_ import StringConfigFile
from pyrig.rig.configs.community.license import LicenseConfigFile
from pyrig.rig.configs.pyproject import PyprojectConfigFile
from pyrig.rig.configs.readme import ReadmeConfigFile
from pyrig.rig.tools.packages.manager import PackageManager

from pyrig_containers.rig.tools.packages.manager import (
    PackageManager as ContainersPackageManager,
)


class ContainerfileConfigFile(StringConfigFile):
    """Generate a Python container image running as a non-root user."""

    @override
    def content(self) -> str:
        """Return the generated Containerfile instructions."""
        return f"""{self.from_image()}
{self.workdir()}

{self.copy_required_binaries()}
{self.copy_required_files()}
{self.copy_required_dirs()}

{self.env()}

{self.run_install_dependencies()}

{self.run_add_and_chown_user()}
{self.user()}

{self.entrypoint()}
{self.command()}
"""

    @override
    def extension(self) -> str:
        """Return an empty string; `Containerfile` has no file extension."""
        return ""

    @override
    def extension_separator(self) -> str:
        """Return an empty separator to avoid a trailing dot."""
        return ""

    @override
    def parent_path(self) -> Path:
        """Return the project root directory."""
        return Path()

    @override
    def stem(self) -> str:
        """Return `"Containerfile"`."""
        return "Containerfile"

    def command(self) -> str:
        """Return the JSON-form CMD instruction."""
        return f"CMD {self.exec_form(self.command_args())}"

    def copy_required_binaries(self) -> str:
        """Return COPY instructions for the required binaries."""
        return "\n".join(
            f"COPY --from={image_url} {image_source_path} {image_destination_path}"
            for image_url, image_source_path, image_destination_path in sorted(
                self.required_binaries(),
            )
        )

    def copy_required_dirs(self) -> str:
        """Return COPY instructions for the required directories."""
        return "\n".join(
            f"COPY {d.as_posix()} {d.as_posix()}" for d in sorted(self.required_dirs())
        )

    def copy_required_files(self) -> str:
        """Return COPY instructions grouping required files by parent directory.

        Paths are expected to be relative to the build context and contain no
        spaces. Destination directories retain their relative paths.
        """
        by_dir: defaultdict[str, list[str]] = defaultdict(list)
        for path in self.required_files():
            parent = f"{path.parent.as_posix()}/"
            by_dir[parent].append(path.as_posix())
        return "\n".join(
            f"COPY {' '.join(sorted(srcs))} {dst}"
            for dst, srcs in sorted(by_dir.items())
        )

    def entrypoint(self) -> str:
        """Return the JSON-form ENTRYPOINT instruction."""
        return f"ENTRYPOINT {self.exec_form(self.entrypoint_args())}"

    def env(self) -> str:
        """Return ENV instructions for the configured environment groups."""
        return "\n".join(
            f"ENV {' '.join(f'{key}={value}' for key, value in sorted(env.items()))}"
            for env in self.environments()
        )

    def from_image(self) -> str:
        """Return the FROM instruction for the base image."""
        return f"FROM {self.base_image()}"

    def run_add_and_chown_user(self) -> str:
        """Return a multiline RUN instruction creating the user and workdir owner."""
        return rf"""RUN {self.add_user_args()} \
    && {self.chown_workdir_args()}"""

    def run_install_dependencies(self) -> str:
        """Return the RUN instruction installing non-development dependencies."""
        return f"RUN {self.install_dependencies_args()}"

    def user(self) -> str:
        """Return the USER instruction selecting the application user ID."""
        return f"USER {self.user_id()}"

    def workdir(self) -> str:
        """Return the WORKDIR instruction for the project directory."""
        return f"WORKDIR /{self.working_dir().as_posix()}"

    def add_user_args(self) -> Args:
        """Return arguments to create the application user and its home directory."""
        return Args(
            "useradd",
            "--create-home",
            f"--uid={self.user_id()}",
            self.username(),
        )

    def base_image(self) -> str:
        """Return the Python slim image for the latest supported Python version."""
        return f"python:{PyprojectConfigFile.I.latest_possible_python_version()}-slim"

    def chown_workdir_args(self) -> Args:
        """Return arguments to give the application user workdir ownership."""
        username = self.username()
        return Args("chown", f"{username}:{username}", Path().as_posix())

    def command_args(self) -> Args:
        """Return the default command arguments for the container."""
        return Args("--help")

    def entrypoint_args(self) -> Args:
        """Return arguments to run the project command with uv."""
        return PackageManager.I.run_args(*self.project_entrypoint_args())

    def environments(self) -> tuple[dict[str, str], ...]:
        """Return the environment groups to include in the container."""
        return (self.python_environment(), self.package_manager_environment())

    def exec_form(self, args: Args) -> str:
        """Return the arguments as a JSON array for exec-form instructions."""
        return json.dumps(list(args))

    def install_dependencies_args(self) -> Args:
        """Return arguments to install the project's dependencies."""
        return PackageManager.I.install_dependencies_args()

    def required_binaries(self) -> tuple[tuple[str, str, str], ...]:
        """Return image and paths for binaries copied into the container."""
        return (ContainersPackageManager.I.container_binary_copy_spec(),)

    def required_dirs(self) -> tuple[Path, ...]:
        """Return source directories to copy from the build context."""
        return (PackageManager.I.package_root(),)

    def required_files(self) -> tuple[Path, ...]:
        """Return metadata and lock files to copy from the build context."""
        return (
            ReadmeConfigFile.I.path(),
            LicenseConfigFile.I.path(),
            PyprojectConfigFile.I.path(),
            PackageManager.I.lock_file(),
        )

    def working_dir(self) -> Path:
        """Return the project name used as the container's working directory."""
        return Path(PackageManager.I.project_name())

    def package_manager_environment(self) -> dict[str, str]:
        """Return the environment settings for the package manager."""
        return PackageManager.I.production_environment()

    def project_entrypoint_args(self) -> Args:
        """Return the project command invoked by the container entrypoint."""
        return Args(PackageManager.I.project_name())

    def python_environment(self) -> dict[str, str]:
        """Return the Python environment settings used in the container."""
        return {
            "PYTHONUNBUFFERED": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }

    def user_id(self) -> int:
        """Return the application user's numeric ID, 1000."""
        return 1000

    def username(self) -> str:
        """Return the application user's name, `appuser`."""
        return "appuser"
