"""Test module."""

from pathlib import Path

import pytest
from pyrig.core.subprocesses import Args

from pyrig_containers.rig.tools.containers.engine import ContainerEngine


class TestContainerEngine:
    """Test class."""

    def test_archive_format(self) -> None:
        """Test method."""
        assert ContainerEngine.I.archive_format() == "oci-archive"

    def test_build_args(self) -> None:
        """Test method."""
        result = ContainerEngine.I.build_args(tags=("image:v1.0.0", "image:latest"))
        assert str(result) == ("podman build --tag=image:v1.0.0 --tag=image:latest .")

        custom_result = ContainerEngine.I.build_args(
            tags=("image:latest",),
            context="src",
        )
        assert str(custom_result) == "podman build --tag=image:latest src"

        extra_result = ContainerEngine.I.build_args(
            "--no-cache",
            tags=("image:latest",),
        )
        assert str(extra_result) == "podman build --tag=image:latest --no-cache ."

    def test_compose_args(self) -> None:
        """Test method."""
        assert tuple(ContainerEngine.I.compose_args("--help")) == (
            "podman-compose",
            "--help",
        )

    def test_compose_provider(self) -> None:
        """Test method."""
        assert ContainerEngine.I.compose_provider() == "podman-compose"

    def test_compose_up_args(self) -> None:
        """Test method."""
        assert tuple(ContainerEngine.I.compose_up_args("--detach")) == (
            "podman-compose",
            "up",
            "--detach",
        )
        assert tuple(
            ContainerEngine.I.compose_up_args("--detach", compose_args=Args("--quiet")),
        ) == ("podman-compose", "--quiet", "up", "--detach")
        assert tuple(
            ContainerEngine.I.compose_up_args(
                remove_orphans=False,
                force_recreate=False,
                build=False,
                wait=False,
                detach=False,
            ),
        ) == ("podman-compose", "up")
        assert tuple(
            ContainerEngine.I.compose_up_args(
                remove_orphans=True,
                force_recreate=True,
                build=True,
                wait=True,
                detach=True,
            ),
        ) == (
            "podman-compose",
            "up",
            "--remove-orphans",
            "--force-recreate",
            "--build",
            "--wait",
            "--detach",
        )

    def test_compose_up_files_args(self) -> None:
        """Test method."""
        assert tuple(
            ContainerEngine.I.compose_up_files_args(
                "--detach",
                files=(Path("compose.yml"), Path("compose.build.yml")),
            ),
        ) == (
            "podman-compose",
            "--file=compose.yml",
            "--file=compose.build.yml",
            "up",
            "--detach",
        )
        assert tuple(
            ContainerEngine.I.compose_up_files_args(
                files=(Path("compose.yml"),),
                compose_args=Args("--quiet"),
            ),
        ) == ("podman-compose", "--file=compose.yml", "--quiet", "up")

    def test_compose_up_production_args(self) -> None:
        """Test method."""
        assert tuple(
            ContainerEngine.I.compose_up_production_args(
                "--quiet",
                files=(Path("compose.yml"), Path("compose.prod.yml")),
            ),
        ) == (
            "podman-compose",
            "--file=compose.yml",
            "--file=compose.prod.yml",
            "up",
            "--remove-orphans",
            "--force-recreate",
            "--wait",
            "--detach",
            "--quiet",
        )
        assert tuple(
            ContainerEngine.I.compose_up_production_args(
                files=(Path("compose.yml"),),
                compose_args=Args("--quiet"),
            ),
        ) == (
            "podman-compose",
            "--file=compose.yml",
            "--quiet",
            "up",
            "--remove-orphans",
            "--force-recreate",
            "--wait",
            "--detach",
        )

    def test_dev_dependencies(self) -> None:
        """Test method."""
        assert ContainerEngine.I.dev_dependencies() == ("podman-compose",)

    def test_group(self) -> None:
        """Test method."""
        result = ContainerEngine.I.group()
        assert isinstance(result, str)
        assert result == "tooling"

    def test_image_url(self) -> None:
        """Test method."""
        assert (
            ContainerEngine.I.image_url()
            == "https://img.shields.io/badge/Container-Podman-A23CD6?logo=podman&logoColor=grey&colorA=0D1F3F&colorB=A23CD6"
        )

    def test_link_url(self) -> None:
        """Test method."""
        assert (
            ContainerEngine.I.link_url()
            == "https://github.com/podman-container-tools/podman"
        )

    def test_login_args(self) -> None:
        """Test method."""
        result = ContainerEngine.I.login_args(
            registry="ghcr.io",
            username="user",
        )
        assert str(result) == "podman login ghcr.io --username=user"
        result = ContainerEngine.I.login_args(
            "--tls-verify=false",
            registry="ghcr.io",
            username="user",
        )
        assert str(result) == "podman login ghcr.io --username=user --tls-verify=false"

    def test_login_pipe_stdin_args(self) -> None:
        """Test the shell pipeline and forwarding of extra login arguments."""
        result = ContainerEngine.I.login_pipe_stdin_args(
            "--tls-verify=false",
            registry="registry.example",
            username='"${USERNAME}"',
            password='"${PASSWORD}"',  # noqa: S106
        )
        assert isinstance(result, Args)
        assert tuple(result) == (
            "printf",
            "'%s'",
            '"${PASSWORD}"',
            "|",
            "podman",
            "login",
            "registry.example",
            '--username="${USERNAME}"',
            "--password-stdin",
            "--tls-verify=false",
        )

    @pytest.mark.parametrize("password_var", ["PASSWORD", "_password2"])
    def test_login_pipe_var_stdin_args(self, password_var: str) -> None:
        """Test the shell-variable login pipeline."""
        result = ContainerEngine.I.login_pipe_var_stdin_args(
            "--tls-verify=false",
            registry="registry.example",
            username='"${USERNAME}"',
            password=password_var,
        )
        assert result == ContainerEngine.I.login_pipe_stdin_args(
            "--tls-verify=false",
            registry="registry.example",
            username='"${USERNAME}"',
            password=f'"${{{password_var}}}"',
        )

    def test_login_stdin_args(self) -> None:
        """Test the stdin flag and forwarding of extra login arguments."""
        result = ContainerEngine.I.login_stdin_args(
            "--tls-verify=false",
            registry="ghcr.io",
            username="user",
        )
        assert str(result) == (
            "podman login ghcr.io --username=user --password-stdin --tls-verify=false"
        )

    def test_manifest_args(self) -> None:
        """Test method."""
        assert tuple(ContainerEngine.I.manifest_args("inspect", "manifest")) == (
            "podman",
            "manifest",
            "inspect",
            "manifest",
        )

    def test_manifest_create_args(self) -> None:
        """Test method."""
        assert tuple(
            ContainerEngine.I.manifest_create_args("--amend", manifest="manifest"),
        ) == ("podman", "manifest", "create", "manifest", "--amend")

    def test_manifest_push_all_args(self) -> None:
        """Test method."""
        args = ContainerEngine.I.manifest_push_all_args(
            "--quiet",
            manifest="manifest",
            destination="registry/image:tag",
        )
        assert tuple(args) == (
            "podman",
            "manifest",
            "push",
            "--all",
            "--quiet",
            "manifest",
            "registry/image:tag",
        )

    def test_manifest_push_args(self) -> None:
        """Test method."""
        args = ContainerEngine.I.manifest_push_args(
            "--quiet",
            manifest="manifest",
            destination="registry/image:tag",
        )
        assert tuple(args) == (
            "podman",
            "manifest",
            "push",
            "--quiet",
            "manifest",
            "registry/image:tag",
        )

    def test_name(self) -> None:
        """Test method."""
        result = ContainerEngine.I.name()
        assert result == "podman"

    def test_save_args(self) -> None:
        """Test method."""
        result = ContainerEngine.I.save_args(
            image="image:latest",
            output="image.tar",
        )
        assert str(result) == (
            "podman save --format=oci-archive --output=image.tar image:latest"
        )
        result = ContainerEngine.I.save_args(
            "--quiet",
            image="image:latest",
            output="image.tar",
            format_="docker-archive",
        )
        assert str(result) == (
            "podman save --format=docker-archive --output=image.tar "
            "--quiet image:latest"
        )
