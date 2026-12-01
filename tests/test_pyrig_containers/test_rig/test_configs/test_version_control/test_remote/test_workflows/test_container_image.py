"""Test module."""

import re
from pathlib import Path

import pytest
import requests

from pyrig_containers.rig.configs.version_control.remote.workflows.container_image import (  # noqa: E501
    ContainerImageWorkflowConfigFile,
)


def test_latest_ubuntu_arm_runner() -> None:
    """Test function."""
    content = """
| Ubuntu 28.10 Arm64 | arm64 | `ubuntu-28.10-arm` | details |
| Ubuntu 28.04 Arm64 | arm64 | `ubuntu-28.04-arm` | details |
| Ubuntu 30.04 | x64 | `ubuntu-30.04-arm` | details |
"""
    assert latest_ubuntu_arm_runner(content) == "ubuntu-28.10-arm"
    with pytest.raises(ValueError, match="max\\(\\) iterable argument is empty"):
        latest_ubuntu_arm_runner("No available images")


class TestContainerImageWorkflowConfigFile:
    """Test class."""

    def test_architecture_runners(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.architecture_runners() == [
            "ubuntu-latest",
            "ubuntu-26.04-arm",
        ]

    def test_container_image_tag_latest(self) -> None:
        """Test method."""
        assert (
            ContainerImageWorkflowConfigFile.I.container_image_tag_latest()
            == "ghcr.io/winipedia/pyrig-containers:latest"
        )

    def test_container_image_tag_version(self) -> None:
        """Test method."""
        assert (
            ContainerImageWorkflowConfigFile.I.container_image_tag_version()
            == 'ghcr.io/winipedia/pyrig-containers:"${VERSION}"'
        )

    def test_image_archive(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.image_archive("ARM64") == Path(
            "image-ARM64.tar",
        )

    def test_image_tag(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.image_tag("X64") == (
            "localhost/image:X64"
        )

    def test_images_dir(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.images_dir() == Path("images")

    def test_insert_actor(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        assert workflow.insert_actor() == "${{ github.actor }}"

    def test_insert_runner_architecture(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.insert_runner_architecture() == (
            "${{ runner.arch }}"
        )

    def test_insert_runner_architecture_expansion(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        assert workflow.insert_runner_architecture_expansion() == '"${RUNNER_ARCH}"'

    def test_job_build(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        job = workflow.job_build()
        timeout = 60
        assert "build" in workflow.job_as_dict(workflow.job_build)
        assert job["permissions"] == {"contents": "read"}
        assert job["runs-on"] == "${{ matrix.os }}"
        assert job["strategy"] == {
            "matrix": {"os": ["ubuntu-latest", "ubuntu-26.04-arm"]},
            "fail-fast": True,
        }
        assert job["timeout-minutes"] == timeout
        assert "outputs" not in job
        assert job["steps"] == workflow.steps_configs(workflow.steps_build())
        assert "environment" not in job
        assert "needs" not in job

    def test_job_publish(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        config = workflow.job_publish()
        timeout = 60
        assert "publish" in workflow.job_as_dict(workflow.job_publish)
        assert config["environment"] == "container-image"
        assert config["timeout-minutes"] == timeout
        assert config["permissions"] == {
            "contents": "read",
            "packages": "write",
        }
        assert config["needs"] == ["build"]
        assert "if" not in config
        assert config["steps"] == workflow.steps_configs(workflow.steps_publish())

    def test_job_publish_needs(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        assert workflow.job_publish_needs() == (workflow.job_build,)

    def test_jobs(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        assert workflow.jobs() == (workflow.job_build, workflow.job_publish)

    def test_manifest_tag(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.manifest_tag() == "manifest"

    def test_permissions_job_build(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.permissions_job_build() == {
            "contents": "read",
        }

    def test_permissions_job_publish(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.permissions_job_publish() == {
            "contents": "read",
            "packages": "write",
        }

    def test_remote_runner_arm(
        self,
        *,
        on_linux_and_latest_python_version_or_not_in_ci: bool,
    ) -> None:
        """Test method."""
        if not on_linux_and_latest_python_version_or_not_in_ci:
            pytest.skip("Remote check runs once in the CI matrix")
        url = "https://raw.githubusercontent.com/actions/runner-images/main/README.md"
        response = requests.get(url, timeout=(3, 10))
        response.raise_for_status()
        latest = latest_ubuntu_arm_runner(response.text)
        configured = ContainerImageWorkflowConfigFile.I.runner_arm()
        assert configured == latest, f"Update ARM runner from {configured} to {latest}"

    def test_runner_amd(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.runner_amd() == "ubuntu-latest"

    def test_runner_arm(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.runner_arm() == "ubuntu-26.04-arm"

    def test_stem(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.stem() == "container-image"

    def test_step_assemble_manifest(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.step_assemble_manifest()["run"] == (
            r'''archives=(images/image-*.tar)
podman \
  manifest \
  create \
  manifest \
  "${archives[@]/#/oci-archive:}"'''
        )

    def test_step_build_image(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_build_image()
        assert (
            step["run"]
            == r"""podman \
  build \
  --tag=localhost/image:"${RUNNER_ARCH}" \
  ."""
        )
        assert "env" not in step

    def test_step_download_image(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_download_image()
        assert step["uses"].startswith("actions/download-artifact@")
        assert step["with"] == {
            "pattern": "image-*.tar",
            "path": "images",
            "merge-multiple": "true",
        }

    def test_step_login_container_registry(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_login_container_registry()
        assert (
            step["run"]
            == r"""printf \
  '%s' \
  "${PASSWORD}" \
  | \
  podman \
  login \
  ghcr.io \
  --username="${USERNAME}" \
  --password-stdin"""
        )
        assert step["env"] == {
            "USERNAME": "${{ github.actor }}",
            "PASSWORD": "${{ secrets.GITHUB_TOKEN }}",
        }

    def test_step_push_latest(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        step = workflow.step_push_latest()
        assert step["run"] == (
            r"""podman \
  manifest \
  push \
  --all \
  manifest \
  ghcr.io/winipedia/pyrig-containers:latest"""
        )

    def test_step_push_version(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_push_version()
        assert (
            step["run"]
            == r'''podman \
  manifest \
  push \
  --all \
  manifest \
  ghcr.io/winipedia/pyrig-containers:"${VERSION}"'''
        )
        assert step["env"] == {
            "VERSION": "${{ steps.extract-version.outputs.version }}",
        }

    def test_step_save_image(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_save_image()
        assert (
            step["run"]
            == r'''podman \
  save \
  --format=oci-archive \
  --output=image-"${RUNNER_ARCH}".tar \
  localhost/image:"${RUNNER_ARCH}"'''
        )
        assert "env" not in step

    def test_step_upload_image(self) -> None:
        """Test method."""
        step = ContainerImageWorkflowConfigFile.I.step_upload_image()
        assert step["uses"].startswith("actions/upload-artifact@")
        assert step["with"] == {
            "name": "image-${{ runner.arch }}.tar",
            "path": "image-${{ runner.arch }}.tar",
            "if-no-files-found": "error",
        }

    def test_steps_build(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        steps = workflow.steps_configs(workflow.steps_build())
        assert [step["id"] for step in steps] == [
            "checkout-repository",
            "build-image",
            "save-image",
            "upload-image",
        ]

    def test_steps_publish(self) -> None:
        """Test method."""
        workflow = ContainerImageWorkflowConfigFile.I
        steps = workflow.steps_configs(workflow.steps_publish())
        ids = [step["id"] for step in steps]
        assert ids == [
            "checkout-repository",
            "setup-package-manager",
            "extract-version",
            "download-image",
            "assemble-manifest",
            "login-container-registry",
            "push-version",
            "push-latest",
        ]

    def test_workflow_triggers(self) -> None:
        """Test method."""
        assert ContainerImageWorkflowConfigFile.I.workflow_triggers() == {
            "workflow_call": {},
        }


def latest_ubuntu_arm_runner(content: str) -> str:
    """Return the newest Ubuntu ARM runner label in the available images table."""
    versions: list[tuple[int, int, str]] = [
        (int(match.group(2)), int(match.group(3)), match.group(1))
        for match in re.finditer(
            r"(?m)^\| Ubuntu \d+\.\d+ Arm64[^|\n]*\|\s*arm64\s*\|"
            r"[^|\n]*?`(ubuntu-(\d+)\.(\d+)-arm)`",
            content,
        )
    ]
    return max(versions)[2]
