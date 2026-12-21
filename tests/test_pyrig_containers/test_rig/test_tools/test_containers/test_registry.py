"""Test module."""

import pytest
import requests

from pyrig_containers.rig.tools.containers.registry import ContainerRegistry


class TestContainerRegistry:
    """Test class."""

    def test_dev_dependencies(self) -> None:
        """Test method."""
        assert ContainerRegistry.I.dev_dependencies() == ()

    def test_group(self) -> None:
        """Test method."""
        assert ContainerRegistry.I.group() == "project-info"

    def test_host(self) -> None:
        """Test method."""
        assert ContainerRegistry.I.host() == "ghcr.io"

    def test_image_name(self) -> None:
        """Test method."""
        assert ContainerRegistry.I.image_name() == "ghcr.io/winipedia/pyrig-containers"

    def test_image_tag(self) -> None:
        """Test method."""
        assert (
            ContainerRegistry.I.image_tag("v1.2.3")
            == "ghcr.io/winipedia/pyrig-containers:v1.2.3"
        )

    def test_image_tag_latest(self) -> None:
        """Test method."""
        assert (
            ContainerRegistry.I.image_tag_latest()
            == "ghcr.io/winipedia/pyrig-containers:latest"
        )

    def test_image_url(
        self,
        *,
        on_linux_and_latest_python_version_or_not_in_ci: bool,
    ) -> None:
        """Test method."""
        assert ContainerRegistry.I.image_url()
        if not on_linux_and_latest_python_version_or_not_in_ci:
            pytest.skip("Live badge check runs once in the CI matrix.")
        response = requests.get(ContainerRegistry.I.image_url(), timeout=(3, 10))
        assert response.status_code == 200  # noqa: PLR2004

    def test_link_url(self) -> None:
        """Test method."""
        assert (
            ContainerRegistry.I.link_url()
            == "https://github.com/Winipedia/pyrig-containers"
            "/pkgs/container/pyrig-containers"
        )

    def test_name(self) -> None:
        """Test method."""
        assert ContainerRegistry.I.name() == "ghcr"
