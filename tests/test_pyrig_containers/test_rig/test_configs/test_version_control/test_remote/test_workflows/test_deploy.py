"""Test module."""

from pyrig_containers.rig.configs.version_control.remote.workflows.deploy import (
    DeployWorkflowConfigFile,
)


class TestDeployWorkflowConfigFile:
    """Test class."""

    def test_job_container_image(self) -> None:
        """Test method."""
        workflow = DeployWorkflowConfigFile.I
        job = workflow.job_as_dict(workflow.job_container_image)["container-image"]
        assert job["uses"] == "$/.github/workflows/container-image.yml"
        assert job["permissions"] == {"contents": "read", "packages": "write"}
        assert "secrets" not in job
        assert "runs-on" not in job
        assert "environment" not in job
        assert "steps" not in job

    def test_jobs(self) -> None:
        """Test method."""
        workflow = DeployWorkflowConfigFile.I
        assert workflow.job_container_image in workflow.jobs()
