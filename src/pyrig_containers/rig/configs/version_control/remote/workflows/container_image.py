"""Reusable workflow that builds and publishes a multi-platform image."""

from collections.abc import Callable
from pathlib import Path
from typing import Any, override

from pyrig.core.resources import resource_content, resource_name_from_func
from pyrig.rig.configs.base.workflow import WorkflowConfigFile

from pyrig_containers.rig import resources
from pyrig_containers.rig.tools.containers.engine import ContainerEngine
from pyrig_containers.rig.tools.containers.registry import ContainerRegistry


class ContainerImageWorkflowConfigFile(WorkflowConfigFile):
    """Build and publish a container image to GHCR."""

    @override
    def jobs(self) -> tuple[Callable[[], dict[str, Any]], ...]:
        """Return the image build and publish jobs."""
        return (self.job_build, self.job_publish)

    @override
    def workflow_triggers(self) -> dict[str, Any]:
        """Return a reusable-workflow trigger."""
        return self.on_workflow_call()

    @override
    def stem(self) -> str:
        """Return the workflow file stem, `container-image`."""
        return "container-image"

    def job_publish(self) -> dict[str, Any]:
        """Assemble and publish the built images after environment approval.

        Returns:
            Publish job configuration.
        """
        return self.job(
            needs=self.job_publish_needs(),
            environment=self.stem(),
            permissions=self.permissions_job_publish(),
            steps=self.steps_publish(),
            timeout_minutes=60,
        )

    def job_publish_needs(self) -> tuple[Callable[[], dict[str, Any]], ...]:
        """Return the image build prerequisite."""
        return (self.job_build,)

    def permissions_job_publish(self) -> dict[str, str]:
        """Return checkout access for version extraction and registry write access."""
        return {
            **self.permission_contents(),
            **self.permission("packages", write=True),
        }

    def steps_publish(self) -> tuple[Callable[[], dict[str, Any]], ...]:
        """Prepare the version and images, then push both multi-platform tags.

        Returns:
            Ordered publish job steps.
        """
        return (
            *self.steps_core_setup(),
            self.step_extract_version,
            self.step_download_image,
            self.step_assemble_manifest,
            self.step_login_container_registry,
            self.step_push_version,
            self.step_push_latest,
        )

    def job_build(self) -> dict[str, Any]:
        """Build and upload image archives on native architecture runners.

        Returns:
            Build job configuration.
        """
        return self.job(
            permissions=self.permissions_job_build(),
            runs_on=self.insert_matrix_os(),
            strategy=self.strategy_matrix_os(os=self.architecture_runners()),
            steps=self.steps_build(),
            timeout_minutes=60,
        )

    def step_assemble_manifest(self) -> dict[str, Any]:
        """Assemble a manifest from the downloaded image archives.

        Returns:
            Manifest assembly step.
        """
        image_pattern = (self.images_dir() / self.image_archive("*")).as_posix()
        image_format = ContainerEngine.I.archive_format()
        archives_var = "archives"
        create_args = ContainerEngine.I.manifest_create_args(
            f'"${{{archives_var}[@]/#/{image_format}:}}"',
            manifest=self.manifest_tag(),
        )
        return self.step(
            run=f"""{archives_var}=({image_pattern})
{create_args.multiline()}""",
        )

    def step_download_image(self) -> dict[str, Any]:
        """Download the architecture-specific image archives.

        Returns:
            Artifact download step.
        """
        return self.step_download_artifact(
            pattern=self.image_archive("*").as_posix(),
            path=self.images_dir(),
            merge_multiple=True,
        )

    def step_login_container_registry(self) -> dict[str, Any]:
        """Build a step that logs podman in to the container registry.

        Authenticates as the workflow actor, using the automatic
        `GITHUB_TOKEN` secret as the password supplied on stdin.

        Returns:
            Step that runs `podman login` against the registry.
        """
        var_username, var_pw = "USERNAME", "PASSWORD"
        return self.step(
            run=ContainerEngine.I.login_pipe_stdin_args(
                registry=ContainerRegistry.I.host(),
                username=self.insert_parameter_expansion(var_username),
                password=self.insert_parameter_expansion(var_pw),
            ).multiline(),
            env={
                var_username: self.insert_actor(),
                var_pw: self.insert_github_token(),
            },
        )

    def step_push_latest(self) -> dict[str, Any]:
        """Build a step that pushes the `latest` image tag to the registry.

        Returns:
            Step that pushes the multi-platform manifest for the `latest` tag.
        """
        return self.step(
            run=ContainerEngine.I.manifest_push_all_args(
                manifest=self.manifest_tag(),
                destination=self.container_image_tag_latest(),
            ).multiline(),
        )

    def step_push_version(self) -> dict[str, Any]:
        """Build a step that pushes the versioned image tag to the registry.

        Returns:
            Step that pushes the multi-platform manifest for the versioned tag.
        """
        return self.step(
            run=ContainerEngine.I.manifest_push_all_args(
                manifest=self.manifest_tag(),
                destination=self.container_image_tag_version(),
            ).multiline(),
            env={
                self.version_var(): self.insert_output_version(),
            },
        )

    def architecture_runners(self) -> list[str]:
        """Return the native runners used for the image builds."""
        return [self.runner_amd(), self.runner_arm()]

    def container_image_tag_latest(self) -> str:
        """Build the project's image reference tagged `latest`.

        Returns:
            Image reference with the `latest` tag.
        """
        return ContainerRegistry.I.image_tag_latest()

    def container_image_tag_version(self) -> str:
        """Build the project's image reference tagged with the project version.

        Returns:
            Image reference tagged with the bare project version.
        """
        return ContainerRegistry.I.image_tag(self.insert_version_expansion())

    def images_dir(self) -> Path:
        """Return the downloaded image archives directory."""
        return Path("images")

    def insert_actor(self) -> str:
        """Return the expression that resolves to the workflow actor.

        Returns:
            GitHub Actions expression for `github.actor`.
        """
        return self.insert_expression("github.actor")

    def manifest_tag(self) -> str:
        """Return the local multi-platform manifest name."""
        return "manifest"

    def permissions_job_build(self) -> dict[str, str]:
        """Return read-only repository access for checkout."""
        return self.permission_contents()

    def steps_build(self) -> tuple[Callable[[], dict[str, Any]], ...]:
        """Check out the project, build the image, and upload its archive.

        Returns:
            Ordered build job steps.
        """
        return (
            self.step_checkout_repository,
            self.step_build_image,
            self.step_save_image,
            self.step_upload_image,
        )

    def runner_amd(self) -> str:
        """Return the AMD64 runner label."""
        return self.UBUNTU_LATEST

    def runner_arm(self) -> str:
        """Return the ARM64 runner label."""
        return resource_content(
            resource_name_from_func(self.runner_arm),
            resources,
        ).strip()

    def step_build_image(self) -> dict[str, Any]:
        """Build a step that builds the container image.

        Uses a local tag to identify the image when saving it.

        Returns:
            Step that runs `podman build`.
        """
        return self.step(
            run=ContainerEngine.I.build_args(
                tags=(self.image_tag(self.insert_runner_architecture_expansion()),),
            ).multiline(),
        )

    def step_save_image(self) -> dict[str, Any]:
        """Save the locally tagged image to a portable archive.

        Returns:
            Image save step.
        """
        return self.step(
            run=ContainerEngine.I.save_args(
                image=self.image_tag(self.insert_runner_architecture_expansion()),
                output=self.image_archive(
                    self.insert_runner_architecture_expansion(),
                ).as_posix(),
            ).multiline(),
        )

    def step_upload_image(self) -> dict[str, Any]:
        """Upload the image archive for the publish job.

        Returns:
            Artifact upload step.
        """
        archive = self.image_archive(self.insert_runner_architecture())
        return self.step_upload_artifact(
            name=archive.as_posix(),
            path=archive,
        )

    def image_archive(self, architecture: str) -> Path:
        """Return the image archive path for an architecture.

        Args:
            architecture: Architecture used in the filename.

        Returns:
            Image archive path.
        """
        return Path(f"image-{architecture}.tar")

    def image_tag(self, architecture: str) -> str:
        """Return the local image tag for an architecture.

        Args:
            architecture: Architecture used in the tag.

        Returns:
            Local image reference.
        """
        return f"localhost/image:{architecture}"

    def insert_runner_architecture(self) -> str:
        """Return the expression for the current runner's architecture."""
        return self.insert_expression("runner.arch")

    def insert_runner_architecture_expansion(self) -> str:
        """Return the shell expansion for the runner architecture."""
        return self.insert_parameter_expansion("RUNNER_ARCH")
