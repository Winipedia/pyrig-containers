"""Podman and Compose commands for managing container images and services."""

from collections.abc import Iterable
from pathlib import Path
from typing import override

from pyrig.core.subprocesses import Args
from pyrig.rig.tools.base.tool import Group, Tool


class ContainerEngine(Tool):
    """Build Podman and Compose command arguments."""

    @override
    def dev_dependencies(self) -> tuple[str, ...]:
        """Return `podman-compose` as a dev dependency; Podman is a system package."""
        return (self.compose_provider(),)

    @override
    def group(self) -> str:
        """Return `Group.TOOLING`."""
        return Group.TOOLING

    @override
    def image_url(self) -> str:
        """Return the Shields.io badge URL for `podman`."""
        return f"https://img.shields.io/badge/Container-{self.shield_name().capitalize()}-A23CD6?logo=podman&logoColor=grey&colorA=0D1F3F&colorB=A23CD6"

    @override
    def link_url(self) -> str:
        """Return the URL of the `podman` project repository."""
        return "https://github.com/podman-container-tools/podman"

    @override
    def name(self) -> str:
        """Return `"podman"`."""
        return "podman"

    def build_args(
        self,
        *args: str,
        tags: Iterable[str] = (),
        context: str = ".",
    ) -> Args:
        """Return arguments to build and tag an image.

        Args:
            *args: Additional arguments before the build context.
            tags: Image references to assign to the image.
            context: Build context directory.

        Returns:
            Args for the `podman build` command.
        """
        tag_args = (f"--tag={tag}" for tag in tags)
        return self.args("build", *tag_args, *args, context)

    def compose_up_production_args(
        self,
        *args: str,
        files: Iterable[Path],
        compose_args: Args | None = None,
    ) -> Args:
        """Return Compose up arguments for the production environment.

        Removes orphaned containers, recreates services, waits for readiness,
        and runs them in the background.

        Args:
            *args: Additional arguments for the Compose up command.
            files: Compose files to use for the production environment.
            compose_args: Additional arguments for the Compose provider.

        Returns:
            Arguments for `podman-compose up` with the production environment flags.
        """
        if compose_args is None:
            compose_args = Args()
        return self.compose_up_files_args(
            *args,
            files=files,
            compose_args=compose_args,
            remove_orphans=True,
            force_recreate=True,
            wait=True,
            detach=True,
        )

    def login_pipe_var_stdin_args(
        self,
        *args: str,
        registry: str,
        username: str,
        password: str,
    ) -> Args:
        """Build a login pipeline using a password from a shell variable.

        Args:
            *args: Additional arguments appended to the login command.
            registry: Registry host to authenticate against.
            username: Account name to log in as.
            password: Name of the shell variable containing the password.

        Returns:
            Arguments for a shell pipeline that runs `podman login`.
        """
        return self.login_pipe_stdin_args(
            *args,
            registry=registry,
            username=username,
            password=f'"${{{password}}}"',
        )

    def manifest_create_args(self, *args: str, manifest: str) -> Args:
        """Return arguments to create a manifest.

        Args:
            *args: Additional arguments after the manifest name.
            manifest: Local manifest name.

        Returns:
            Arguments for `podman manifest create`.
        """
        return self.manifest_args("create", manifest, *args)

    def manifest_push_all_args(
        self,
        *args: str,
        manifest: str,
        destination: str,
    ) -> Args:
        """Return arguments to push a manifest and all its images.

        Args:
            *args: Additional arguments before the manifest name.
            manifest: Local manifest name.
            destination: Destination image reference.

        Returns:
            Arguments for `podman manifest push --all`.
        """
        return self.manifest_push_args(
            "--all",
            *args,
            manifest=manifest,
            destination=destination,
        )

    def save_args(
        self,
        *args: str,
        image: str,
        output: str,
        format_: str | None = None,
    ) -> Args:
        """Build args to save an image in an archive.

        Args:
            *args: Additional arguments appended before the image reference.
            image: Local image reference to save.
            output: Archive file path.
            format_: Archive format, or `None` to use `archive_format()`.

        Returns:
            Args for the `podman save` command.
        """
        if format_ is None:
            format_ = self.archive_format()
        return self.args(
            "save",
            f"--format={format_}",
            f"--output={output}",
            *args,
            image,
        )

    def archive_format(self) -> str:
        """Return the image archive format."""
        return "oci-archive"

    def compose_up_files_args(
        self,
        *args: str,
        files: Iterable[Path],
        compose_args: Args | None = None,
        **kwargs: bool,
    ) -> Args:
        """Return Compose up arguments using the selected files.

        Args:
            *args: Arguments for the `up` command.
            files: Compose files to include.
            compose_args: Additional arguments for the Compose provider.
            **kwargs: Boolean options passed to `compose_up_args`.

        Returns:
            Arguments for `podman-compose up`.
        """
        if compose_args is None:
            compose_args = Args()
        return self.compose_up_args(
            *args,
            compose_args=Args(
                *(f"--file={file.as_posix()}" for file in files),
                *compose_args,
            ),
            **kwargs,
        )

    def login_pipe_stdin_args(
        self,
        *args: str,
        registry: str,
        username: str,
        password: str,
    ) -> Args:
        """Build a shell pipeline that supplies a registry password on stdin.

        Args:
            *args: Additional arguments appended to the login command.
            registry: Registry host to authenticate against.
            username: Account name to log in as.
            password: Password. A quoted shell variable expansion is recommended.

        Returns:
            Arguments for a shell pipeline that runs `podman login`.
        """
        return Args(
            "printf",
            "'%s'",
            password,
            "|",
            *self.login_stdin_args(*args, registry=registry, username=username),
        )

    def manifest_push_args(self, *args: str, manifest: str, destination: str) -> Args:
        """Return arguments to push a manifest.

        Args:
            *args: Additional arguments before the manifest name.
            manifest: Local manifest name.
            destination: Destination image reference.

        Returns:
            Arguments for `podman manifest push`.
        """
        return self.manifest_args("push", *args, manifest, destination)

    def compose_up_args(  # noqa: PLR0913
        self,
        *args: str,
        remove_orphans: bool = False,
        force_recreate: bool = False,
        build: bool = False,
        wait: bool = False,
        detach: bool = False,
        compose_args: Args | None = None,
    ) -> Args:
        """Return arguments for the Compose up command.

        Args:
            *args: Arguments for the `up` command.
            remove_orphans: If `True`, add the `--remove-orphans` flag.
            force_recreate: If `True`, add the `--force-recreate` flag.
            build: If `True`, add the `--build` flag.
            wait: If `True`, add the `--wait` flag.
            detach: If `True`, add the `--detach` flag.
            compose_args: Additional arguments for the Compose provider.

        Returns:
            Arguments for `podman-compose up`.
        """
        if compose_args is None:
            compose_args = Args()

        up_args = ()
        if remove_orphans:
            up_args = (*up_args, "--remove-orphans")
        if force_recreate:
            up_args = (*up_args, "--force-recreate")
        if build:
            up_args = (*up_args, "--build")
        if wait:
            up_args = (*up_args, "--wait")
        if detach:
            up_args = (*up_args, "--detach")

        return self.compose_args(
            *compose_args,
            "up",
            *up_args,
            *args,
        )

    def login_stdin_args(
        self,
        *args: str,
        registry: str,
        username: str,
    ) -> Args:
        """Build login arguments to read the password from stdin.

        Args:
            *args: Additional arguments appended to the command.
            registry: Registry host to authenticate against.
            username: Account name to log in as.

        Returns:
            Arguments for `podman login --password-stdin`.
        """
        return self.login_args(
            "--password-stdin",
            *args,
            registry=registry,
            username=username,
        )

    def manifest_args(self, *args: str) -> Args:
        """Return arguments for a manifest command.

        Args:
            *args: Arguments following `podman manifest`.

        Returns:
            Arguments for `podman manifest`.
        """
        return self.args("manifest", *args)

    def compose_args(self, *args: str) -> Args:
        """Return arguments for the Compose provider.

        Args:
            *args: Arguments for the Compose provider.

        Returns:
            Arguments for `podman-compose`.
        """
        return Args(self.compose_provider(), *args)

    def login_args(
        self,
        *args: str,
        registry: str,
        username: str,
    ) -> Args:
        """Build arguments to authenticate with a container registry.

        Args:
            *args: Additional arguments appended to the command.
            registry: Registry host to authenticate against (e.g. `ghcr.io`).
            username: Account name to log in as.

        Returns:
            Arguments for `podman login`.
        """
        return self.args(
            "login",
            registry,
            f"--username={username}",
            *args,
        )

    def compose_provider(self) -> str:
        """Return the Compose provider for Podman."""
        return f"{self.name()}-compose"
